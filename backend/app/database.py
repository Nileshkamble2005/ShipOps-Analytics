import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import OperationalError
from backend.app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("shipops.database")

Base = declarative_base()

SessionLocal = None
engine = None
is_sqlite = False

def init_db_connection():
    global engine, SessionLocal, is_sqlite
    
    # Try PostgreSQL first
    try:
        logger.info("Attempting connection to PostgreSQL database...")
        # Mask password in log
        parsed_url = settings.DATABASE_URL
        if "@" in parsed_url:
            db_host = parsed_url.split("@")[-1]
            logger.info(f"Connecting to database host: {db_host}")
        
        engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
        # Force a connection test
        with engine.connect() as conn:
            # Run simple query to verify
            conn.execute(text("SELECT 1"))
        
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        logger.info("Successfully connected to PostgreSQL database.")
        return
    except OperationalError as e:
        logger.warning(f"Failed to connect to PostgreSQL database. Error: {e}")
        logger.info("Attempting to connect to default 'postgres' database to create 'shipops_db'...")
        
        # Try to connect to default 'postgres' database to create 'shipops_db'
        try:
            if "/" in settings.DATABASE_URL:
                base_url = settings.DATABASE_URL.rsplit('/', 1)[0] + '/postgres'
                temp_engine = create_engine(base_url, isolation_level="AUTOCOMMIT")
                with temp_engine.connect() as conn:
                    # Check if database exists
                    result = conn.execute(text("SELECT 1 FROM pg_database WHERE datname='shipops_db'"))
                    if not result.scalar():
                        conn.execute(text("CREATE DATABASE shipops_db"))
                        logger.info("Database 'shipops_db' created successfully.")
                    else:
                        logger.info("Database 'shipops_db' already exists but was unreachable earlier.")
                temp_engine.dispose()
                
                # Retry connection to shipops_db
                engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
                logger.info("Connected to PostgreSQL database after auto-creation.")
                return
            else:
                raise ValueError("Invalid DATABASE_URL format")
        except Exception as create_err:
            logger.error(f"Failed to auto-create or connect to PostgreSQL database: {create_err}")
            
    # Fallback to SQLite
    logger.warning("PostgreSQL connection failed. Falling back to SQLite local database...")
    try:
        engine = create_engine(
            settings.SQLITE_FALLBACK_URL, 
            connect_args={"check_same_thread": False}
        )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        is_sqlite = True
        logger.info(f"Connected to SQLite database at {settings.SQLITE_FALLBACK_URL}")
    except Exception as sqlite_err:
        logger.critical(f"SQLite fallback also failed: {sqlite_err}")
        raise sqlite_err

# Initialize connection
init_db_connection()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
