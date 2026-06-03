# 异步的程序 缓存请求队列
import asyncio
import redis.asyncio as redis
from fastapi import FastAPI, Depends
from typing import Dict

app = FastAPI()

# Redis 连接池
redis_pool = redis.ConnectionPool(host="localhost", port=6379, db=0, decode_responses=True)

async def get_redis() -> redis.Redis:
    """依赖注入，获取Redis连接"""
    return redis.Redis(connection_pool=redis_pool)


async def process_request(request_data: Dict, redis: redis.Redis):
    """模拟异步处理请求"""
    await asyncio.sleep(1)  # 模拟耗时操作
    print(f"Processed request: {request_data}")

async def enqueue_request(request_data: Dict, redis: redis.Redis):
    """将请求放入 Redis Streams 队列"""
    await redis.xadd("request_queue", request_data)

@app.post("/submit")
async def submit_request(request_data: Dict, redis: redis.Redis = Depends(get_redis)):
    """提交请求，放入队列"""
    await enqueue_request(request_data, redis)
    return {"message": "Request submitted successfully"}

async def consume_queue(redis: redis.Redis):
    """异步消费者，从队列中取出请求并处理"""
    while True:
        try:
            # 从 Redis Streams 中读取一条消息 (阻塞，设置 timeout)
            result = await redis.xreadgroup(
                groupname="mygroup",
                consumername="consumer1",
                streams={"request_queue": ">"},  # ">" 表示读取新消息
                count=1,
                block=5000,  # 阻塞 5 秒
            )

            if result:
                stream_name, messages = result[0]
                message_id, message_data = messages[0]
                request_data = message_data
                await process_request(request_data, redis)
                # 确认消息已处理
                await redis.xack("request_queue", "mygroup", message_id)
            else:
                print("No new messages, waiting...")

            await asyncio.sleep(0.1)  # 避免 CPU 占用过高
        except Exception as e:
            print(f"Error consuming queue: {e}")
            await asyncio.sleep(1)


@app.on_event("startup")
async def startup_event():
    """启动事件，创建 Redis 消费者组"""
    redis_client = redis.Redis(connection_pool=redis_pool)
    try:
        await redis_client.xgroup_create(name="request_queue", groupname="mygroup", id="0", mkstream=True)
    except redis.ResponseError as e:
        if str(e) == "BUSYGROUP Consumer Group name already exists":
            print("Consumer group already exists.")
        else:
            raise e
    asyncio.create_task(consume_queue(redis_client))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)