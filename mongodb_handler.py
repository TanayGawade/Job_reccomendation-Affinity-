from pymongo import MongoClient
import os
import pymongo
from parsers.decorators import handle_exception
from bson import ObjectId
from parsers.logger import AppLogger
import yaml
from dotenv import load_dotenv
from config import get_config

load_dotenv()

logger = AppLogger('MongoDB Handler').get_logger()


class MongoDBConnection:
    _put_client = None
    _read_client = None

    def __init__(self):
        self.put_uri = os.environ.get("PUT_MONGO_URI")
        self.read_uri = os.environ.get("READ_MONGO_URI")

    @classmethod
    def get_put_client(cls, uri):
        if cls._put_client is None:
            cls._put_client = MongoClient(uri)
        return cls._put_client

    @classmethod
    def get_read_client(cls, uri):
        if cls._read_client is None:
            cls._read_client = MongoClient(uri)
        return cls._read_client

    def __enter__(self):
        self.connection = self.get_put_client(self.put_uri)
        self.old_connection = self.get_read_client(self.read_uri)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        # Connections are reused, so we do not close them here.
        pass

class MongoDBHandler:
    def __init__(self):
        config = get_config()
        self.app_database_name = config.get("mongo_databases", {}).get("app")
        self.projects_collection_name = config.get("mongo_collections", {}).get("projects")
        self.resumes_collection_name = config.get("mongo_collections", {}).get("resumes")
        self.ml_database_name = config.get("mongo_databases", {}).get("ai")
        self.parsed_projects_collection_name = config.get("mongo_collections", {}).get("parsed_projects")
        self.parsed_resumes_collection_name = config.get("mongo_collections", {}).get("parsed_resumes")

    def get_project(self, project_id):
        query = {
            "_id": ObjectId(project_id)
        }

        with MongoDBConnection() as mongo:
            found_project = mongo.old_connection[self.app_database_name][self.projects_collection_name].find_one(query)

            if found_project is None:
                logger.warning(f"Couldn't find project with ID {project_id}")
                return {}
            
            return {
                "project_name": found_project.get("NombreOportunidad"),
                "project_description": found_project.get("DescribeProyecto"),
                "majors": found_project.get("SeleccionaCarrera", []).split(', ') + found_project.get("empleos_alternativos", []),
                "hard_skills": found_project.get("habilidadesTecnicas"),
                "approved_by": found_project.get("approvedBy", []),
                "type": found_project.get("tipoDeServicioDeseado"),
                "source": found_project.get("tipo"),
                "status": found_project.get("status"),
                "contract_type": found_project.get("modalidadDeContratacion")
            }

    def get_resume(self, resume_id):
        query = {
            "_id": ObjectId(resume_id)
        }

        with MongoDBConnection() as mongo:
            found_cv = mongo.old_connection[self.app_database_name][self.resumes_collection_name].find_one(query)

            if found_cv is None:
                logger.warning(f"Couldn't find resume with ID {resume_id}")
                return {}
            
            soft = found_cv.get("soft_skills") or []
            soft_names = [s.get("nombre") if isinstance(s, dict) else s for s in soft]
            return {
                "main_skills": (found_cv.get("aptitudes_principales") or [])
                + (found_cv.get("hard_skills") or [])
                + [s for s in soft_names if s],
                "resume_abstract": found_cv.get("extracto"),
                "education": [edu.get("Titulo_Certificacion", "") for edu in found_cv.get("educacion", [])],
                "experience": self.parse_experience(found_cv),
                "current_position": found_cv.get("info_personal", {}).get("profesion_actual")
            }

    def upsert_parsed_document(self, document, collection):
        query = {
            "id": document["id"]
        }

        if collection == "projects":
            collection_name = self.parsed_projects_collection_name
        else:
            collection_name = self.parsed_resumes_collection_name

        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][collection_name].update_one(query, {"$set": document}, upsert=True)

            if result.upserted_id:
                logger.debug(f"Inserted new document with ID: {result.upserted_id}")
            else:
                logger.debug("Updated document.")

    def find_documents_with_matching_items(self, collection, search_list):
        # search_list=None => sin filtro por major (scorea contra todas las activas)
        query = {}
        if search_list is not None:
            query["majors"] = {"$in": search_list}

        if collection == "projects":
            collection_name = self.parsed_projects_collection_name
            query["status"] = "En espera"
        else:
            collection_name = self.parsed_resumes_collection_name

        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][collection_name].find(query)
            return list(result)

    def parse_experience(self, cv):
        from dateutil import parser as date_parser
        from datetime import datetime
        if not isinstance(cv, dict) or 'experiencia' not in cv:
            return 0
        
        total_months = 0
        if cv.get('experiencia') is not None:
            for exp in cv.get('experiencia', []):
                start_date_str = exp.get('fecha_inicio')
                end_date_str = exp.get('fecha_finalizacion')
                
                if start_date_str:
                    try:
                        start_date = date_parser.parse(start_date_str, fuzzy=True)
                        if end_date_str:
                            try:
                                end_date = date_parser.parse(end_date_str, fuzzy=True)
                            except Exception:
                                end_date = datetime.now()
                        else:
                            end_date = datetime.now()
                        
                        months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)
                        if months > 0:
                            total_months += months
                    except Exception:
                        pass
        
        return total_months
    
    def find_parsed_resume(self, id_resume: str) -> bool:
        query = {"id": ObjectId(id_resume)}
        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][self.parsed_resumes_collection_name].find_one(query)
        return result is not None and len(result) > 0
    

    def delete_project(self, id_project: str) -> bool:
        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][self.parsed_projects_collection_name].delete_many({"id": ObjectId(id_project)})
            return result.deleted_count > 0

    def delete_resume(self, id_resume: str) -> bool:
        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][self.parsed_resumes_collection_name].delete_many({"id": ObjectId(id_resume)})
            return result.deleted_count > 0
        
    def get_parsed_resume(self, id_resume: str) -> dict:
        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][self.parsed_resumes_collection_name].find_one({"id": ObjectId(id_resume)})

        return result

    def get_parsed_project(self, id_project: str) -> dict:
        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][self.parsed_projects_collection_name].find_one({"id": ObjectId(id_project)})
        
        return result
    
    def list_parsed_projects_ids(self) -> list:
        with MongoDBConnection() as mongo:
            result = mongo.connection[self.ml_database_name][self.parsed_projects_collection_name].find(projection = {"id"})

            return list(result)
        
    def get_inactive_projects(self) -> set:
        with MongoDBConnection() as mongo:
            expired_projects = mongo.old_connection[self.app_database_name][self.projects_collection_name].find(
                {"status": { "$ne": "En espera" }},
                projection={"_id": 1, "status": 1}
            )
            expired_projects = list(expired_projects)
            project_status_map = {str(proj["_id"]):proj["status"] for proj in expired_projects}
            return  project_status_map
        
    def update_project_status(self, project_id: str, status: str):
        try:
            with MongoDBConnection() as mongo:
                result = mongo.connection[self.ml_database_name][self.parsed_projects_collection_name].update_one({"id": ObjectId(project_id)}, {"$set": {"status": status}})
            
            if result.modified_count > 0:
                logger.debug(f"Updated status for project with ID {project_id} to {status}")
                return True
            else:
                logger.warning(f"Project ID {project_id} not found or status is the same. No update performed.")
                return False
        except Exception as e:
            logger.error(f"Error updating project status for project ID {project_id}: {e}")
            return False
        
    def update_projects_status(self, projects_status):
        try:
            with MongoDBConnection() as mongo:
                bulk_updates = [
                    pymongo.UpdateOne({"id": ObjectId(project_id)}, {"$set": {"status": status}})
                    for project_id, status in projects_status.items()
                ]
                result = mongo.connection[self.ml_database_name][self.parsed_projects_collection_name].bulk_write(bulk_updates)
            
            if result.modified_count > 0:
                logger.debug(f"Updated status for {result.modified_count} projects")
                return True
            else:
                logger.warning("No projects found or statuses unchanged. No update performed.")
                return False
        except Exception as e:
            logger.error(f"Error updating project statuses: {e}")
            return False
