# backend/database.py
import aiomysql
import os
import ssl
from dotenv import load_dotenv

# Load variables from our .env file
load_dotenv()

_pool = None


def _ssl_context():
    """Hosted MySQL requires TLS. Leave both settings empty for a local MySQL server.
    - DB_SSL_CA=/path/ca.pem  -> TLS verified with the provider's CA file (e.g. Aiven)
    - DB_SSL=true             -> TLS verified with the system's trusted CAs (e.g. TiDB Cloud)
    """
    ca_path = os.getenv("DB_SSL_CA", "").strip()
    if ca_path:
        return ssl.create_default_context(cafile=ca_path)
    if os.getenv("DB_SSL", "").strip().lower() in ("1", "true", "yes"):
        return ssl.create_default_context()
    return None


async def get_pool():
    global _pool
    if _pool is None:
        _pool = await aiomysql.create_pool(
            ssl=_ssl_context(),
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            db=os.getenv("DB_NAME", "contractscan"),
            autocommit=True, # Automatically commit transactions
            minsize=2,
            maxsize=10,
        )
    return _pool

async def query(sql: str, params: tuple = ()):
    """Use this for fetching data (SELECT statements)"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(sql, params)
            return await cur.fetchall()

async def execute(sql: str, params: tuple = ()):
    """Use this for inserting/updating data (INSERT/UPDATE statements)"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(sql, params)

# Add this to the bottom of backend/database.py
async def close_pool():
    global _pool
    if _pool is not None:
        _pool.close()
        await _pool.wait_closed()
        _pool = None