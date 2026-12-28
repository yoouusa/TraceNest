"""Bind selected models and create an empty TraceNest knowledge base and agent."""
import getpass,json,os,sys,urllib.request,urllib.error
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parent.parent

def make(api,name,chat,emb,rank=None):
    kb=api('/knowledge-bases',dict(name=name,description='TraceNest · 混合检索与自动 Wiki',
        embedding_model_id=emb,summary_model_id=chat,
        chunking_config=dict(chunk_size=512,chunk_overlap=48,enable_parent_child=True,
            parent_chunk_size=4096,child_chunk_size=384,separators=['\n\n','\n','。','！','？','. ']),
        indexing_strategy=dict(vector_enabled=True,keyword_enabled=True,wiki_enabled=True,graph_enabled=False),
        wiki_config=dict(auto_generate=True,synthesis_model_id=chat,extraction_granularity='standard'),
        question_generation_config=dict(enabled=True,question_count=3)))['data']
    print('已创建知识库',name,kb['id'])
    preset=api('/agents/builtin-wiki-researcher')['data']['config']
    tools=['wiki_search','wiki_read_page','read_document']
    if rank:tools.append('search_knowledge')
    preset.update(model_id=chat,rerank_model_id=rank or '',max_iterations=10,kb_selection_mode='selected',
                  knowledge_bases=[kb['id']],allowed_tools=tools,web_search_enabled=False)
    agent=api('/agents',dict(name=name+' · 维基问答',config=preset))['data']
    print('已创建智能体',agent['name'],agent['id'])
    return kb,agent

def main():
    config=dict(x.split('=',1) for x in (root/'.env').read_text(encoding='utf-8-sig').splitlines() if x and '=' in x and not x.startswith('#'))
    url='http://127.0.0.1:'+str(int(config['FRONTEND_PORT']))+'/api/v1'
    token=''
    class LocalOnly(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    local=urllib.request.build_opener(urllib.request.ProxyHandler({}),LocalOnly())
    def api(route,obj=None):
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        req=urllib.request.Request(url+route,None if obj is None else json.dumps(obj).encode(),headers=headers)
        try:
            with local.open(req,timeout=30) as r:return json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f'{route} 请求失败，HTTP {e.code}。请检查本地账号、当前空间权限及模型配置。')
    print('请使用本地 WeKnora 账号。此向导仅新建空知识库和智能体。')
    email=input('邮箱 > ').strip()
    login=api('/auth/login',dict(email=email,password=getpass.getpass('本地密码 > ')))
    token=login['token']
    print('当前空间',(login.get('active_tenant') or {}).get('name',''))
    models=api('/models')['data'] or []
    def pick(kind,label,optional=False):
        options=[m for m in models if m['type']==kind]
        if not options:
            if optional:return None
            sys.exit('请先在网页中添加并测试'+label+'。')
        print(label)
        for i,m in enumerate(options,1):print(i,m.get('display_name') or m['name'],m['name'])
        while True:
            x=input('输入编号'+('，回车跳过' if optional else '')+' > ').strip()
            if not x and optional:return None
            if x.isdigit() and 1<=int(x)<=len(options):return options[int(x)-1]['id']
    chat=pick('KnowledgeQA','对话模型（需支持工具调用）')
    emb=pick('Embedding','向量模型')
    rank=pick('Rerank','重排模型',True)
    if not rank:print('未绑定重排模型。维基智能体仅使用 Wiki 搜索、页面阅读和原文阅读。')
    name=input('新知识库名称（留空自动生成） > ').strip() or 'TraceNest '+datetime.now().strftime('%m%d-%H%M%S')
    make(api,name,chat,emb,rank)
    print('刷新网页后即可上传资料。系统将调用你选择的模型生成向量、问题、摘要和 Wiki，可能产生费用。')
if __name__=='__main__':
    try:main()
    except (KeyError,ValueError,OSError) as e:sys.exit('请检查服务、.env 与模型配置。'+str(e))
