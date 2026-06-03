from fastapi import FastAPI
from fastapi_limiter import FastAPILimiter
import uvicorn
import redis.asyncio as redis
from contextlib import asynccontextmanager
from asgi_correlation_id import CorrelationIdMiddleware
from langchain_community.callbacks import get_openai_callback
import time
import uuid
# import sys,io
# from db.session import init_db 
# app = FastAPI()
#
#
# @app.get("/")
# async def root():
#     return {"message": "Hello World"}
#
#
# @app.get("/hello/{name}")
# async def say_hello(name: str):
#     return {"message": f"Hello {name}"}

from api.main import router as api_router
from core.config import settings
from core.logging import logger
# from core.errors import INTERNAL_SERVER_ERROR_MESSAGE
from fastapi import FastAPI, Request, Response
from fastapi.routing import APIRoute






def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"

def request_id_generator() -> str:
    # return uuid.uuid4().hex
    return f"REQ-{int(time.time())}-{uuid.uuid4().hex[:8]}"


async def cleanup_resources():
    """Clean up all resources when the application shuts down."""
    logger.info("Application shutting down, cleaning up resources...")
    await AzureDocumentProcessor.cleanup_cached_processors()
    logger.info("Resource cleanup completed.")

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # --- 启动时 (Startup) ---用于限流，如每分钟只能访问5次
#     print("Starting up: Initializing Redis and Limiter...")
#
#     # 1. 创建 Redis 连接
#     # 建议把 redis URL 放在 settings 里，例如 settings.REDIS_URL
#     redis_url = getattr(settings, "REDIS_URL", "redis://localhost:6379")
#     redis_connection = redis.from_url(redis_url, encoding="utf-8", decode_responses=True)
#
#     # 2. 初始化 FastAPILimiter
#     await FastAPILimiter.init(redis_connection)
#
#     yield  # 应用运行中...
#
#     # --- 关闭时 (Shutdown) ---
#     print("Shutting down: Closing Redis connection...")
#     await redis_connection.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- 启动时 (Startup) ---用于限流，如每分钟只能访问5次
    print("Starting up: Initializing Redis and Limiter...")

    # 1. 创建 Redis 连接
    # 建议把 redis URL 放在 settings 里，例如 settings.REDIS_URL
    redis_url = getattr(settings, "REDIS_URL", "redis://localhost:6379")
    app.state.redis = redis.from_url(redis_url, encoding="utf-8", decode_responses=True)

    # 2. 初始化 FastAPILimiter
    await FastAPILimiter.init(app.state.redis)

    yield  # 应用运行中...

    # --- 关闭时 (Shutdown) ---
    print("Shutting down: Closing Redis connection...")
    await app.state.redis.close()

def get_application() -> FastAPI:
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_PREFIX}/openapi.json",
        generate_unique_id_function=custom_generate_unique_id,
        lifespan=lifespan,
    )
    # application.middleware("http")(log_request)
    # application.middleware("http")(catch_exceptions_middleware)
    # if settings.BACKEND_CORS_ORIGINS:
    #     application.add_middleware(
    #         CORSMiddleware,
    #         allow_origins=[str(origin).strip("/") for origin in settings.BACKEND_CORS_ORIGINS],
    #         allow_credentials=True,
    #         allow_methods=["*"],
    #         allow_headers=["*"],
    #     )

    # Register the cleanup handler to be called on application shutdown
    # application.add_event_handler("shutdown", cleanup_resources)
    application.add_middleware(
        CorrelationIdMiddleware,
        # generator=request_id_generator,  # <--- 这里替换默认的 uuid
        # header_name="X-Request-ID",  # (可选) 还可以自定义请求头的名字
        # validate_header=False  # (可选) 如果前端传了非 UUID 格式的 ID，关掉验证防止报错
    )

    @application.middleware("http")
    async def monitor_openai_cost(request: Request, call_next):
        # 1. 开启统计上下文
        with get_openai_callback() as cb:
            # 2. 调用 call_next，去执行真正的路由逻辑
            response = await call_next(request)

            # 3. 请求处理完后，cb 中就有了本次请求所有的 Token 数据
            # 这里你可以选择 print，或者记录到日志，或者存数据库
            if cb.total_tokens > 0:  # 只有真正调用了 LLM 才打印，避免刷屏
                print(f"====== OpenAI Statistics ({request.url.path}) ======")
                print(f"Total Tokens: {cb.total_tokens}")
                print(f"Prompt Tokens: {cb.prompt_tokens}")
                print(f"Completion Tokens: {cb.completion_tokens}")
                print(f"Total Cost (USD): ${cb.total_cost}")
                logger.info(f"====== OpenAI Statistics ({request.url.path}) ======")
                logger.info(f"Total Tokens: {cb.total_tokens}")
                logger.info(f"Prompt Tokens: {cb.prompt_tokens}")
                logger.info(f"Completion Tokens: {cb.completion_tokens}")
                logger.info(f"Total Cost (USD): ${cb.total_cost}")
                # # (可选) 将消耗数据写入 Response Headers 返回给前端
                # response.headers["X-OpenAI-Cost"] = str(cb.total_cost)
                # response.headers["X-Total-Tokens"] = str(cb.total_tokens)

        return response

    application.include_router(api_router, prefix=settings.API_PREFIX)
    return application


app = get_application()

if __name__ == "__main__":

    uvicorn.run(app)