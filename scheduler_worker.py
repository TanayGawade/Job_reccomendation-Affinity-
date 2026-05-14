import time
from apscheduler.schedulers.background import BackgroundScheduler
import pytz
from app_helper import AppHelper
from parsers.logger import AppLogger
import os
from dotenv import load_dotenv

load_dotenv()

logger = AppLogger("Scheduler").get_logger()
colombia_tz = pytz.timezone("America/Bogota")
app_helper = AppHelper()

def close_expired_projects():
    logger.info("Running close_expired_projects job...")
    try:
        current_stored_projects = app_helper.mongo_handler.list_parsed_projects_ids()
        inactive_projects_map = app_helper.mongo_handler.get_inactive_projects()

        current_stored_projects = {str(proj.get("id")) for proj in current_stored_projects}

        projects_to_close = {proj:inactive_projects_map.get(proj) for proj in current_stored_projects if proj in inactive_projects_map} 
        
        if projects_to_close:
            app_helper.perform_close_projects(projects_to_close)
            logger.info(f"Closed {len(projects_to_close)} projects.")
        else:
            logger.info("No projects to close.")
    except Exception as e:
        logger.error(f"Error in close_expired_projects: {e}")

if __name__ == "__main__":
    logger.info("Starting scheduler worker...")
    scheduler = BackgroundScheduler(timezone=colombia_tz)
    scheduler.add_job(close_expired_projects, 'cron', hour=0, minute=0)
    scheduler.start()
    
    try:
        while True:
            time.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Scheduler worker stopped.")
