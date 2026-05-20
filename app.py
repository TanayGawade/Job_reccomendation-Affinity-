import os
import json
import asyncio
import boto3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, Security, HTTPException, status
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from dotenv import load_dotenv

from config import get_config
from parsers.models.create_resume_request import CreateResumeRequest
from parsers.models.create_project_request import CreateProjectRequest
from parsers.models.update_resume_request import UpdateResumeRequest
from parsers.models.update_project_request import UpdateProjectRequest
from parsers.models.delete_project_request import DeleteProjectRequest
from parsers.models.delete_resume_request import DeleteResumeRequest
from parsers.models.close_project_request import CloseProjectRequest
from parsers.models.modify_approvals_project_request import ModifyApprovalsProjectRequest
from parsers.models.apply_request import ApplyRequest
from parsers.decorators import handle_exception
from parsers.logger import AppLogger
from app_helper import AppHelper

load_dotenv()

logger = AppLogger("App").get_logger()

config = get_config()
QUEUE_URL = config.get("sqs_url")

API_KEY = os.environ.get("API_KEY")
if not API_KEY:
    raise RuntimeError("CRITICAL ERROR: API_KEY environment variable is not set. You must configure this to secure your endpoints.")

api_key_header = APIKeyHeader(name="X-API-Key")

def get_api_key(api_key_header: str = Security(api_key_header)):
    if api_key_header == API_KEY:
        return api_key_header
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing API Key",
    )

sqs = boto3.client("sqs", region_name="us-east-2")
app_helper = AppHelper()

async def consume_queue():
    while True:
        response = sqs.receive_message(
            QueueUrl=QUEUE_URL,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=10,
            VisibilityTimeout=120
        )
        if "Messages" in response:
            for message in response["Messages"]:
                logger.info(f"Processing message: {message['Body']}")
                try:
                    process_message(message["Body"])
                    sqs.delete_message(
                        QueueUrl=QUEUE_URL,
                        ReceiptHandle=message["ReceiptHandle"]
                    )
                    logger.info("Message processed and removed from queue.")
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
        else:
            logger.debug("Waiting for messages.")
        await asyncio.sleep(5)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting the SQS consumer in the background...")
    task = asyncio.create_task(consume_queue())
    yield
    task.cancel()

app = FastAPI(docs_url="/api/docs", lifespan=lifespan)

FRONTEND_ORIGINS = os.environ.get("FRONTEND_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health():
    return {"message": "Success!"}

@handle_exception(logger)
@app.post("/api/project", dependencies=[Depends(get_api_key)])
def add_project(request: CreateProjectRequest):
    created = app_helper.create_project(request)
    if created:
        logger.info(f"Created project with id {request.id}")
        return {"message": f"Created project with id {request.id}"}
    logger.warning(f"Couldn't create project with id {request.id}. It is an external project")
    return {"message": f"Couldn't create project with id {request.id}. It is an external project"}

@handle_exception(logger)
@app.post("/api/resume", dependencies=[Depends(get_api_key)])
def add_cv(request: CreateResumeRequest):
    created = app_helper.create_resume(request, method="post")
    if created:
        logger.info(f"Created resume with id {request.id}")
        return {"message": f"Created resume with id {request.id}"}
    logger.warning(f"Couldn't create resume with id {request.id}.")
    return {"message": f"Couldn't create resume with id {request.id}."}

@handle_exception(logger)
@app.put("/api/resume", dependencies=[Depends(get_api_key)])
def update_cv(request: UpdateResumeRequest):
    created = app_helper.create_resume(request, method="put")
    if created:
        logger.info(f"Updated resume with id {request.id}")
        return {"message": f"Updated resume with id {request.id}"}
    logger.warning(f"Couldn't update resume with id {request.id}.")
    return {"message": f"Couldn't update resume with id {request.id}."}

@handle_exception(logger)
@app.put("/api/project", dependencies=[Depends(get_api_key)])
def update_project(request: UpdateProjectRequest):
    created = app_helper.create_project(request)
    if created:
        logger.info(f"Updated project with id {request.id}")
        return {"message": f"Updated project with id {request.id}"}
    logger.warning(f"Couldn't update project with id {request.id}. It is an external project")
    return {"message": f"Couldn't update project with id {request.id}. It is an external project"}

@handle_exception(logger)
@app.delete("/api/project", dependencies=[Depends(get_api_key)])
def delete_project(request: DeleteProjectRequest):
    deleted = app_helper.perform_delete_project(request)
    if deleted:
        logger.info(f"Deleted project with id {request.id}")
        return {"message": f"Deleted project with id {request.id}"}
    logger.warning(f"Couldn't delete project with id {request.id}. It is an external project")
    return {"message": f"Couldn't delete project with id {request.id}. It is an external project"}

@handle_exception(logger)
@app.delete("/api/resume", dependencies=[Depends(get_api_key)])
def delete_resume(request: DeleteResumeRequest):
    created = app_helper.perform_delete_resume(request)
    if created:
        logger.info(f"Updated resume with id {request.id}")
        return {"message": f"Updated resume with id {request.id}"}
    logger.warning(f"Couldn't update resume with id {request.id}.")
    return {"message": f"Couldn't update resume with id {request.id}."}

@handle_exception(logger)
@app.patch("/api/project/close", dependencies=[Depends(get_api_key)])
def close_project(request: CloseProjectRequest):
    closed = app_helper.perform_close_project(request)
    if closed:
        logger.info(f"Closed project with id {request.id}")
        return {"message": f"Closed project with id {request.id}"}
    logger.warning(f"Couldn't close project with id {request.id}.")
    return {"message": f"Couldn't close project with id {request.id}."}

@handle_exception(logger)
@app.patch("/api/project/approvedby", dependencies=[Depends(get_api_key)])
def modify_approved_institutions(request: ModifyApprovalsProjectRequest):
    updated = app_helper.perform_modify_approved_institutions(request)
    if updated:
        logger.info(f"Modified approvals for project with id {request.id}")
        return {"message": f"Modified approvals for project with id {request.id}"}
    logger.warning(f"Couldn't modify approvals for project with id {request.id}.")
    return {"message": f"Couldn't modify approvals for project with id {request.id}."}

@handle_exception(logger)
@app.post("/api/resume/apply", dependencies=[Depends(get_api_key)])
def apply(request: ApplyRequest):
    updated = app_helper.apply(request)
    if updated:
        logger.info(f"Applied resume with id {request.id_resume} to project with id {request.id_project}")
        return {"message": f"Applied resume with id {request.id_resume} to project with id {request.id_project}"}
    logger.warning(f"Couldn't apply for project with id {request.id_project} with resume with id {request.id_resume}.")
    return {"message": f"Applied resume with id {request.id_resume} to project with id {request.id_project}"}

@app.get("/api/get_feedback_data", dependencies=[Depends(get_api_key)])
async def get_feedback_data():
    try:
        rows = app_helper.get_feedback_data()

        response_data = {
            "timestamps": [row["week_start"].strftime("%Y-%m-%d") for row in rows],
            "likes": [row["likes"] for row in rows],
            "dislikes": [row["dislikes"] for row in rows],
        }

        return response_data
    except Exception as e:
        logger.error(f"Error in /api/get_feedback_data: {e}")
        return {"error": "Unable to fetch feedback data"}
    

@app.get("/api/dashboard", response_class=HTMLResponse, dependencies=[Depends(get_api_key)])
async def dashboard():
    with open("./templates/dashboard.html", "r") as file:
        return HTMLResponse(content=file.read())

@app.get("/api/affinity/{entity_type}/{entity_id}", dependencies=[Depends(get_api_key)])
def get_affinity_scores(entity_type: str, entity_id: str):
    if entity_type not in ["resume", "project"]:
        raise HTTPException(status_code=400, detail="Invalid entity_type. Must be 'resume' or 'project'.")
    
    scores = app_helper.get_affinity_scores(entity_id, entity_type)
    if not scores:
        return {"message": f"No affinity scores found for {entity_type} {entity_id}", "scores": {}}
    
    return {"entity_id": entity_id, "entity_type": entity_type, "scores": scores}

def process_message(message_body: str):
    try:
        message = json.loads(message_body)

        operation = message["action"]
        entity = message["entity"]
        data = message["body"]

        if entity == "project":
            if operation == "create":
                app_helper.create_project(CreateProjectRequest.model_validate(data))
            elif operation == "update":
                app_helper.create_project(UpdateProjectRequest.model_validate(data))
            elif operation == "delete":
                app_helper.perform_delete_project(DeleteProjectRequest.model_validate(data))
            elif operation == "update status":
                app_helper.perform_close_project(CloseProjectRequest.model_validate(data))
            elif operation == "update approvals":
                app_helper.perform_modify_approved_institutions(ModifyApprovalsProjectRequest.model_validate(data))
        elif entity == "resume":
            if operation == "create":
                app_helper.create_resume(CreateResumeRequest.model_validate(data), method="post")
            elif operation == "update":
                app_helper.create_resume(UpdateResumeRequest.model_validate(data), method="put")
            elif operation == "delete":
                app_helper.perform_delete_resume(DeleteResumeRequest.model_validate(data))
            elif operation == "apply":
                app_helper.apply(ApplyRequest.model_validate(data))

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON format: {e} - Body: {message_body}")
    except KeyError as e:
        logger.error(f"Missing key in message: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")