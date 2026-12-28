"""TraceNest local deployment. Python 3.9+, standard library only."""
import os,sys,secrets,subprocess,time,urllib.request,webbrowser,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
ENV=ROOT/'.env'
SERVICES=['postgres','redis','docreader-auth-init','docreader','app','frontend']
COMPOSE=['docker','compose','-p','tracenest','--env-file','.env','-f','compose.yaml']

def initialize():
    if not ENV.exists():
        vals=dict(WEKNORA_VERSION='v0.9.3',FRONTEND_PORT='18180',APP_PORT='18181',
                  DEFAULT_LOCALE='zh-CN',TZ='Asia/Shanghai',GIN_MODE='release',LOG_LEVEL='info',
                  AUTO_MIGRATE='true',AUTO_RECOVER_DIRTY='false',APP_HOST='app',
                  DB_DRIVER='postgres',DB_HOST='postgres',DB_PORT='5432',DB_NAME='WeKnora',DB_USER='postgres',
                  REDIS_ADDR='redis:6379',REDIS_DB='0',REDIS_PREFIX='stream:',STREAM_MANAGER_TYPE='redis',
                  RETRIEVE_DRIVER='postgres',STORAGE_TYPE='local',LOCAL_STORAGE_BASE_DIR='/data/files',
                  DOCREADER_ADDR='docreader:50051',DOCREADER_TRANSPORT='grpc',OLLAMA_OPTIONAL='true',
                  OLLAMA_BASE_URL='http://host.docker.internal:11434',WEKNORA_TENANT_ENABLE_RBAC='true',
                  DISABLE_REGISTRATION='false',OIDC_AUTH_ENABLE='false',NEO4J_ENABLE='false',
                  WEKNORA_SANDBOX_DOCKER_ENABLED='false',WEKNORA_SANDBOX_ALLOW_PRIVATE_ENDPOINTS='false',
                  LANGFUSE_PUBLIC_KEY='',LANGFUSE_SECRET_KEY='',LANGFUSE_HOST='')
        for k in ['DB_PASSWORD','REDIS_PASSWORD','SYSTEM_AES_KEY','JWT_SECRET','SYSTEM_SIGNING_KEY']:
            vals[k]=secrets.token_hex(32)
        with os.fdopen(os.open(ENV,os.O_WRONLY|os.O_EXCL|os.O_CREAT,0o600),'w',encoding='utf-8') as f:
            f.write('# Local secrets. Back up together with your database. Never commit this file.\n')
            for k,v in vals.items():
                f.write(f'{k}={v}\n')
        print('已生成部署配置及独立密钥。')
    return dict(line.strip().split('=',1) for line in ENV.read_text(encoding='utf-8-sig').splitlines()
                if '=' in line and not line.lstrip().startswith('#'))

def main():
    action=sys.argv[1] if len(sys.argv)>1 else 'start'
    if action not in ('start','stop','init','status','logs','check'):
        sys.exit('python run.py [start|stop|init|status|logs|check]')
    if action in ('stop','logs','status') and not ENV.is_file():
        sys.exit('未找到本目录的 .env，请检查解压位置。')
    cfg=initialize()
    if action=='init':return
    if not shutil.which('docker'): sys.exit('请安装 Docker Desktop（Linux 容器模式）或 Docker Engine + Compose v2。')
    env=os.environ.copy()
    for k in cfg: env.pop(k,None)
    env.pop('COMPOSE_PROFILES',None)
    def dc(*args):
        subprocess.run(COMPOSE+list(args),check=True,env=env)
    dc('config','-q')
    if action=='check':return
    subprocess.run(['docker','info','--format','{{.ServerVersion}}'],check=True)
    if action=='stop':return dc('stop',*SERVICES)
    if action=='logs':return dc('logs','--tail','100',*SERVICES)
    if action=='status':return dc('ps','-a')
    for key in ('SYSTEM_AES_KEY','SYSTEM_SIGNING_KEY','JWT_SECRET','DB_PASSWORD','REDIS_PASSWORD'):
        if not cfg.get(key):sys.exit(f'.env 缺少 {key}，请恢复原配置。')
    if action=='start':dc('pull','--policy','missing',*SERVICES)
    dc('up','-d','--no-build',*SERVICES)
    url='http://127.0.0.1:'+cfg['FRONTEND_PORT']
    health='http://127.0.0.1:'+cfg['APP_PORT']+'/health'
    local=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(120):
        try:
            with local.open(health,timeout=3) as h,local.open(url+'/tracenest/',timeout=3) as ui:
                if h.status==200 and ui.status==200 and b'TraceNest' in ui.read(4096):
                    print('TraceNest 已就绪',url+'/tracenest/', ' | WeKnora',url)
                    if os.name=='nt':webbrowser.open(url+'/tracenest/')
                    return
        except OSError:pass
        time.sleep(3)
    dc('ps','-a')
    sys.exit('未能确认就绪。请运行 python run.py logs 检查。')

if __name__=='__main__':
    try:main()
    except subprocess.CalledProcessError as e:
        sys.exit('命令执行失败，请查看上方 Docker 输出。返回码 '+str(e.returncode))
