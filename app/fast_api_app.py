# Logger init
from contextlib import asynccontextmanager
from logging.config import dictConfig

from fastapi import FastAPI
from fastapi_pagination import add_pagination
from starlette.status import HTTP_400_BAD_REQUEST

from app.app_bootstrap import bootstrap
from app.core.exception_handler.root import root_exception_handlers
from app.core.exception_handler.validations import DataValidationError
from app.core.middlewares.cors import setup_cors
from app.libs.beanie_odm_ext.mongo_db import mongo_client_manager
from app.libs.managment.conf import settings
from app.settings.logging import logger_settings
from app.settings.routes import root_router
from app.utils.mongo_conf import transform_settings_to_mongo

dictConfig(logger_settings.model_dump())


@asynccontextmanager
async def lifespan(fast_app: FastAPI):
    await mongo_client_manager.init_beanie_db(
        db_name=settings.MONGO_DB_NAME,
        mongo_connection_params=transform_settings_to_mongo(settings),
        models_list=bootstrap.context["beanie_models"],
    )
    yield
    await mongo_client_manager.close()


# Fast Api init
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.APP_VERSION,
    openapi_url=settings.OPENAPI_URL,
    debug=settings.DEBUG,
    docs_url=settings.DOCS_URL,
    redoc_url=settings.REDOCK_URL,
    lifespan=lifespan,
    user_middleware=[setup_cors()],
    exception_handlers=root_exception_handlers(),
    responses={
        HTTP_400_BAD_REQUEST: {
            "model": DataValidationError,
            "description": "Validation Error Response",
        },
    },
)

add_pagination(app)
app.include_router(router=root_router)
