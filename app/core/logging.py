import logging
import os
from .config import settings
# from asgi_correlation_id.log_filters import CeleryTracingIdsFilter
from asgi_correlation_id import correlation_id
from logging.handlers import TimedRotatingFileHandler

logging.getLogger("pymupdf").setLevel(logging.WARNING)
logging.getLogger("PIL").setLevel(logging.WARNING)
logging.getLogger("openai").setLevel(logging.WARNING)
logging.getLogger("azure").setLevel(logging.WARNING)

logger = logging.getLogger("IDP")

logger.setLevel(logging.DEBUG)  # 设置日志级别
class RobustCorrelationIdFilter(logging.Filter):
    def filter(self, record):
        # 尝试获取 ID
        cid = correlation_id.get()
        # 关键点：如果没有 ID (比如在启动时)，强制给一个默认值
        if not cid:
            cid = "-"
        # 将 ID 注入到日志记录中
        record.correlation_id = cid
        return True

cid_filter = RobustCorrelationIdFilter()
logger.addFilter(cid_filter)

log_file = settings.log_file
file_path = os.path.join(os.getcwd(), log_file)
os.makedirs(os.path.dirname(file_path), exist_ok=True)
# fh = logging.FileHandler(file_path)
fh = TimedRotatingFileHandler(
    file_path,
    when='D',
    interval=7,
    backupCount=12,
    encoding='utf-8'
)
fh.setLevel(logging.DEBUG)

fh.addFilter(cid_filter)

# 创建 formatter，并添加到 handler
formatter = logging.Formatter('%(asctime)s -[%(correlation_id)s] - %(name)s - %(levelname)s - %(message)s')
fh.setFormatter(formatter)

# 将 handler 添加到 logger
logger.addHandler(fh)