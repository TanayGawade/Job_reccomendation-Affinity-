from mongodb_handler import MongoDBHandler
from postgres_handler import PostgresHandler
from pipeline import Pipeline
import pickle as pkl
from parsers.project_parser import ProjectParser
from parsers.resume_parser import ResumeParser
from parsers.logger import AppLogger
from bson import ObjectId
from dotenv import load_dotenv
import os

load_dotenv()

class AppHelper:
    def __init__(self):
        self.mongo_handler = MongoDBHandler()
        self.project_parser = ProjectParser()
        self.resume_parser = ResumeParser()
        self.pipeline = Pipeline()
        model_path = os.path.join(os.path.dirname(__file__), 'objects', 'model.pkl')
        self.model = pkl.load(open(model_path, 'rb'))
        self.logger = AppLogger("App").get_logger()

    
    def parse_project(self, project_id):
        self.logger.debug(f"Parsing project with id {project_id}")
        project = self.mongo_handler.get_project(project_id=project_id)
        if not project:
            self.logger.warning(f"Project with ID {project_id} not found.")
            return None
        parsed_project = self.project_parser.run(project)
        parsed_project["id"] = ObjectId(project_id)
        parsed_project["approved_by"] = project.get("approved_by")
        parsed_project["type"] = project.get("type")
        parsed_project["status"] = project.get("status")
        self.logger.info(f"Parsed project with id {project_id}")
        return parsed_project

    
    def parse_resume(self, resume_id):
        self.logger.debug(f"Parsing resume with id {resume_id}")
        resume = self.mongo_handler.get_resume(resume_id=resume_id)
        if not resume:
            self.logger.warning(f"Resume with ID {resume_id} not found.")
            return None
        parsed_resume = self.resume_parser.run(resume)
        parsed_resume['id'] = ObjectId(resume_id)
        self.logger.info(f"Parsed resume with id {resume_id}")
        return parsed_resume

    
    EDUCATION_LEVELS = ['high_school', 'associate', 'bachelor', 'master', 'doctorate']

    # Skills demasiado comunes: no discriminan y, si una vacante solo pide estas,
    # inflan el score de cualquier CV que las tenga.
    GENERIC_SKILLS = {
        'excel', 'microsoft excel', 'advanced excel', 'excel avanzado',
        'powerpoint', 'microsoft powerpoint', 'word', 'microsoft word',
        'microsoft office', 'office', 'ms office', 'ofimatica', 'ofimática',
        'outlook', 'google workspace', 'google drive', 'g suite',
        'email', 'correo electronico', 'internet', 'mecanografia', 'mecanografía',
        'data_entry', 'data entry', 'otro', 'other',
    }

    def _major_overlap(self, resume, project):
        rm = set(m.strip().lower() for m in (resume.get('majors') or []) if m)
        pm = set(m.strip().lower() for m in (project.get('majors') or []) if m)
        if not rm or not pm:
            return 0.5
        inter = rm & pm
        if not inter:
            return 0.0
        return len(inter) / len(rm | pm)

    def _skills_coverage(self, resume, project):
        ps_all = [s.strip().lower() for s in (project.get('technical_skills') or []) if s]
        ps = [s for s in ps_all if s not in self.GENERIC_SKILLS]
        if not ps:
            # La vacante no pide skills discriminantes (solo genéricas o ninguna):
            # base baja para no inflar matches irrelevantes.
            return 0.2
        rs = set(s.strip().lower() for s in (resume.get('technical_skills') or []) if s)
        matched = sum(1 for s in ps if s in rs)
        return matched / len(ps)

    def _experience_fit(self, resume, project):
        r = int(resume.get('experience') or 0)
        p = int(project.get('experience') or 0)
        if p == 0:
            return 0.4 if r > 12 else 1.0
        if r >= p:
            excess = r - p
            return 1.0 if excess <= 24 else max(0.4, 1.0 - (excess - 24) / 60.0)
        gap = p - r
        return max(0.0, 1.0 - gap / max(p, 12))

    def _education_fit(self, resume, project):
        rl, pl = resume.get('education_level'), project.get('education_level')
        if not rl or not pl:
            return 0.5
        try:
            ri = self.EDUCATION_LEVELS.index(rl)
            pi = self.EDUCATION_LEVELS.index(pl)
        except ValueError:
            return 0.5
        if ri == pi:
            return 1.0
        if ri > pi:
            return 0.8
        return max(0.0, 1.0 - (pi - ri) * 0.3)

    def _text_sim(self, a_list, b_list):
        pp = self.pipeline.pp
        a = pp.replace_synonyms(pp.normalize_text(', '.join(a_list or [])))
        b = pp.replace_synonyms(pp.normalize_text(', '.join(b_list or [])))
        if not a or not b:
            return None
        return pp.calculate_average_similarity(a, b)

    def _soft_skills_fit(self, resume, project):
        return self._text_sim(resume.get('soft_skills'), project.get('soft_skills'))

    def _culture_fit(self, resume, project):
        return self._text_sim(resume.get('culture'), project.get('culture'))

    def calculate_compatibility(self, parsed_resume, parsed_project, model=None):
        # Sobrecalificacion (candidato con experiencia vs vacante que no pide
        # experiencia): NO se anula el match. Se penaliza via el componente de
        # experiencia (_experience_fit devuelve 0.4 en este caso) para que el
        # candidato siga visible pero rankee mas abajo, en vez del 0 duro previo.
        pp = self.pipeline.pp
        major = self._major_overlap(parsed_resume, parsed_project)
        cov = self._skills_coverage(parsed_resume, parsed_project)
        exp = self._experience_fit(parsed_resume, parsed_project)
        edu = self._education_fit(parsed_resume, parsed_project)
        skills_sim = list(pp.calculate_skills_similarity(parsed_resume, parsed_project).values())[0]
        kw_sim = list(pp.calculate_keywords_similarity(parsed_resume, parsed_project).values())[0]
        score = (
            cov * 35 +
            skills_sim * 20 +
            major * 15 +
            exp * 15 +
            edu * 10 +
            kw_sim * 5
        )
        # Cross-field knockout: sin major compartido y skills débiles -> penalización fuerte.
        if major <= 0.0 and cov < 0.15 and skills_sim < 0.3:
            score *= 0.35
        # Habilidades blandas y cultura organizacional: aditivas y retro-compatibles.
        # Si no hay datos en ambos lados de una dimension, no altera el score.
        extras = [s for s in (
            self._soft_skills_fit(parsed_resume, parsed_project),
            self._culture_fit(parsed_resume, parsed_project),
        ) if s is not None]
        if extras:
            w = 0.20
            extra_avg = sum(extras) / len(extras)
            score = score * (1 - w) + extra_avg * 100 * w
        return float(round(max(0.0, min(score, 100.0)), 2))

    def compatibility_breakdown(self, parsed_resume, parsed_project):
        soft = self._soft_skills_fit(parsed_resume, parsed_project)
        culture = self._culture_fit(parsed_resume, parsed_project)
        return {
            "technical": round(self._skills_coverage(parsed_resume, parsed_project) * 100, 2),
            "soft_skills": None if soft is None else round(soft * 100, 2),
            "culture": None if culture is None else round(culture * 100, 2),
            "experience": round(self._experience_fit(parsed_resume, parsed_project) * 100, 2),
            "education": round(self._education_fit(parsed_resume, parsed_project) * 100, 2),
            "total": self.calculate_compatibility(parsed_resume, parsed_project),
        }


    
    def calculate_compatible_resumes(self, parsed_project, model):
        majors = parsed_project['majors']
        compatible_resumes = list(self.mongo_handler.find_documents_with_matching_items(
            collection="resumes",
            search_list=majors
        ))
        
        compatibilities = {
            str(resume['id']): max(0, min(self.calculate_compatibility(parsed_resume=resume, parsed_project=parsed_project, model=model), 100))
            for resume in compatible_resumes
        }
        return compatibilities

    
    def calculate_compatible_projects(self, parsed_resume, model):
        # Scorea contra vacantes del major del CV (rápido). El listado general usa
        # el híbrido del front (afinidad del matchmaking si existe, si no estimación local).
        majors = parsed_resume['majors']
        compatible_projects = self.mongo_handler.find_documents_with_matching_items(
            collection="projects",
            search_list=majors
        )
        
        compatibilities = {
            str(project['id']): max(0, min(self.calculate_compatibility(parsed_resume=parsed_resume, parsed_project=project, model=model), 100))
            for project in compatible_projects
        }
        return compatibilities

    def resume_exists(self, id_resume):
        return self.mongo_handler.find_parsed_resume(id_resume)
    
    def create_resume(self, request, method="post"):
        id_resume = request.id

        if method == "post" and self.resume_exists(id_resume):
            self.logger.info(f"Resume {id_resume} already exists.")
            return False
        
        parsed_resume = self.parse_resume(id_resume)

        if not parsed_resume:
            return False
        self.mongo_handler.upsert_parsed_document(document=parsed_resume, collection="resumes")
        compatibilities = self.calculate_compatible_projects(parsed_resume, self.model)
        with PostgresHandler() as handler:
            handler.upsert_compatibilities(key_id=id_resume, compatibilities=compatibilities, entity_type="resume")
        return True


    def create_project(self, request):
        id_project = request.id
        parsed_project = self.parse_project(id_project)
        if not parsed_project or parsed_project.get("source") == "externo":
            return False
        with PostgresHandler() as postgres_handler:
            postgres_handler.upsert_project_filters(parsed_project=parsed_project)
        self.mongo_handler.upsert_parsed_document(document=parsed_project, collection="projects")
        compatibilities = self.calculate_compatible_resumes(parsed_project, self.model)
        with PostgresHandler() as postgres_handler:
            postgres_handler.upsert_compatibilities(key_id=id_project, compatibilities=compatibilities, entity_type="project")
        return True
    
    def perform_delete_project(self, request):
        id = request.id
        self.logger.debug(f"Starting project deletion process for project ID: {id}")

        try:
            with PostgresHandler() as postgres_handler:
                self.logger.debug(f"Attempting to delete project ID {id} from PostgreSQL.")
                result_postgres = postgres_handler.delete_project(project_id=id)
                if result_postgres:
                    self.logger.info(f"Successfully deleted project ID {id} from PostgreSQL.")
                else:
                    self.logger.warning(f"Project ID {id} was not found or could not be deleted in PostgreSQL.")

        except Exception as e:
            self.logger.error(f"Error while deleting project ID {id} from PostgreSQL: {e}")
            result_postgres = False

        try:
            self.logger.debug(f"Attempting to delete project ID {id} from MongoDB.")
            result_mongo = self.mongo_handler.delete_project(id_project=id)
            if result_mongo:
                self.logger.info(f"Successfully deleted project ID {id} from MongoDB.")
            else:
                self.logger.warning(f"Project ID {id} was not found or could not be deleted in MongoDB.")

        except Exception as e:
            self.logger.error(f"Error while deleting project ID {id} from MongoDB: {e}")
            result_mongo = False

        overall_result = result_postgres and result_mongo

        if overall_result:
            self.logger.info(f"Project ID {id} successfully deleted from both PostgreSQL and MongoDB.")
        else:
            self.logger.warning(f"Project ID {id} could not be fully deleted. PostgreSQL: {result_postgres}, MongoDB: {result_mongo}.")

        return overall_result


    def perform_delete_resume(self, request):
        id = request.id
        self.logger.debug(f"Starting resume deletion process for resume ID: {id}")

        try:
            with PostgresHandler() as postgres_handler:
                self.logger.debug(f"Attempting to delete resume ID {id} from PostgreSQL.")
                result_postgres = postgres_handler.delete_resume(resume_id=id)
                if result_postgres:
                    self.logger.info(f"Successfully deleted resume ID {id} from PostgreSQL.")
                else:
                    self.logger.warning(f"Resume ID {id} was not found or could not be deleted in PostgreSQL.")

        except Exception as e:
            self.logger.error(f"Error while deleting resume ID {id} from PostgreSQL: {e}")
            result_postgres = False

        try:
            self.logger.debug(f"Attempting to delete resume ID {id} from MongoDB.")
            result_mongo = self.mongo_handler.delete_resume(id_resume=id)
            if result_mongo:
                self.logger.info(f"Successfully deleted resume ID {id} from MongoDB.")
            else:
                self.logger.warning(f"Resume ID {id} was not found or could not be deleted in MongoDB.")

        except Exception as e:
            self.logger.error(f"Error while deleting resume ID {id} from MongoDB: {e}")
            result_mongo = False

        overall_result = result_postgres and result_mongo

        if overall_result:
            self.logger.info(f"Resume ID {id} successfully deleted from both PostgreSQL and MongoDB.")
        else:
            self.logger.warning(f"Resume ID {id} could not be fully deleted. PostgreSQL: {result_postgres}, MongoDB: {result_mongo}.")

        return overall_result

    def perform_close_project(self, request):
        id = request.id
        project = self.mongo_handler.get_project(project_id=id)
        status = project.get("status")
        with PostgresHandler() as postgres_handler:
            result = postgres_handler.update_project_status(project_id=id, status=status)
        self.mongo_handler.update_project_status(project_id=id, status=status)
        return result

    def perform_close_projects(self, project_ids):
        
        with PostgresHandler() as postgres_handler:
            postgres_handler.update_projects_status(project_ids)
        
        self.mongo_handler.update_projects_status(project_ids)
        
        return True

    def perform_modify_approved_institutions(self, request):
        id = request.id
        project = self.mongo_handler.get_project(project_id=id)
        approved_by = '-'.join(project.get("approved_by", []))
        with PostgresHandler() as postgres_handler:
            result = postgres_handler.update_project_approved_by(project_id=id, approved_by=approved_by)
        return result
    
    def apply(self, request):
        id_resume = request.id_resume
        id_project = request.id_project
        
        parsed_resume = self.mongo_handler.get_parsed_resume(id_resume)
        parsed_project = self.mongo_handler.get_parsed_project(id_project)

        if not parsed_resume or not parsed_project:
            return False
        
        compatibilities = {
            str(parsed_project['id']): max(0, min(self.calculate_compatibility(parsed_resume=parsed_resume, parsed_project=parsed_project, model=self.model), 100))
        }
        
        with PostgresHandler() as handler:
            handler.upsert_compatibilities(key_id=id_resume, compatibilities=compatibilities, entity_type="resume")
        return True
    
    def get_feedback_data(self):

        with PostgresHandler() as handler:
            result = handler.fetch_feedback_data()

        return result

    def get_affinity_scores(self, entity_id, entity_type):
        with PostgresHandler() as handler:
            return handler.get_affinity_scores(entity_id=entity_id, entity_type=entity_type)