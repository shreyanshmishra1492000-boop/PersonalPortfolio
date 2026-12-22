import os
import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("ADMIN_JWT_SECRET", secrets.token_urlsafe(48))

from app.database import Base, get_db
from app.main import app
from app.seed import seed_database
from app.services.admin_auth_service import create_admin_account


TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")


@pytest.fixture
def test_engine():
    connect_args = {"check_same_thread": False} if TEST_DATABASE_URL.startswith("sqlite") else {}
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args=connect_args,
        poolclass=StaticPool if TEST_DATABASE_URL.startswith("sqlite") else None,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    session = sessionmaker(bind=test_engine, expire_on_commit=False)
    with session() as db:
        seed_database(db)
        yield db


@pytest.fixture
def admin_credentials(db_session):
    password = secrets.token_urlsafe(18)
    admin = create_admin_account(db_session, "admin@example.com", password)
    return admin.email, password


@pytest.fixture
def client(test_engine):
    testing_session = sessionmaker(bind=test_engine, expire_on_commit=False)
    with testing_session() as seed_session:
        seed_database(seed_session)

    def override_get_db():
        with testing_session() as db:
            try:
                yield db
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
