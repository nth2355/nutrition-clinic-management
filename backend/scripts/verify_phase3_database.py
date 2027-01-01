"""Explicit local-development upgrade verification. Never resets data or prints credentials."""
import os,json,hashlib,subprocess
from pathlib import Path
from sqlalchemy import create_engine,inspect,text,select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from alembic import command
from alembic.config import Config
from app.core.config import get_settings
from app.shared.models import Role,Permission
from scripts.seed_dev import seed
from app.modules.auth.policy import seed_permissions

ROOT=Path(__file__).resolve().parents[2]
def main():
    settings=get_settings();url=make_url(settings.database_url)
    if os.getenv("RUN_DEVELOPMENT_DATABASE_VERIFICATION")!="1" or settings.app_env!="development" or url.database!="nurturecare" or url.host not in {"127.0.0.1","localhost","::1"} or url.query:
        raise SystemExit("Refusing: explicit local development verification required")
    paths=sorted((ROOT/"backend/migrations/versions").glob("*.py"))
    hashes={}
    for p in paths:
        canonical=p.read_text(encoding="utf-8").replace("\r\n","\n").encode()
        hashes[p.name]=hashlib.sha256(canonical).hexdigest()
        if "_0001_" in p.name or "_0002_" in p.name:
            original=subprocess.check_output(["git","show","a45e483:"+p.relative_to(ROOT).as_posix()],cwd=ROOT)
            assert original.replace(b"\r\n",b"\n")==canonical,"Applied migration differs from accepted baseline"
    engine=create_engine(url,hide_parameters=True,connect_args={"connect_timeout":5})
    def counts():
        with engine.connect() as c:
            return {t:c.scalar(text('SELECT count(*) FROM "'+t+'"')) for t in inspect(c).get_table_names() if t!="alembic_version"}
    with engine.connect() as c: before_revision=c.scalar(text("select version_num from alembic_version"))
    assert before_revision in {"20261229_0002","20261230_0003"},"Unexpected development revision"
    before=counts()
    with Session(engine) as db:
        old_codes=set(db.scalars(select(Permission.code)))
        grants={r.code:{p.code for p in r.permissions} for r in db.scalars(select(Role))}
    cfg=Config(str(ROOT/"backend/alembic.ini"));cfg.set_main_option("script_location",str(ROOT/"backend/migrations"))
    command.upgrade(cfg,"head")
    after=counts()
    assert all(after[t]==n for t,n in before.items()),"Migration changed existing row counts"
    command.check(cfg)
    snapshots=[]
    for _ in range(2):
        with Session(engine) as db:
            seed(db);seed_permissions(db);db.commit()
            current={r.code:{p.code for p in r.permissions} for r in db.scalars(select(Role))}
            assert all((current[code]&old_codes)==rights for code,rights in grants.items()),"Existing permission grants changed"
        snapshots.append({"counts":counts(),"grants":{k:sorted(v) for k,v in current.items()}})
    assert snapshots[0]==snapshots[1],"Seed is not idempotent"
    with engine.connect() as c: revision=c.scalar(text("select version_num from alembic_version"))
    evidence={"revision_before":before_revision,"revision_after":revision,"tables":len(after),
        "existing_row_counts_preserved":True,"seed_runs":2,"seed_consistent":True,"existing_grants_preserved":True,
        "alembic_check":"passed","migration_sha256_lf":hashes,"row_counts_before":before,"row_counts_after_migration":after}
    (ROOT/"docs/database/PHASE03_DATABASE_VERIFICATION.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    engine.dispose()
    print("Development upgrade/schema/row preservation/seed twice/grant preservation: PASS; tables="+str(len(after)))
if __name__=="__main__":main()
