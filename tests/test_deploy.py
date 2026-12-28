"""Run without Docker or external accounts via python -m unittest discover -s tests."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from deploy.setup_kb import make


class DeploymentTests(unittest.TestCase):
    def test_secrets_created_once_in_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            script = shutil.copy(ROOT / 'run.py', temp)
            env = Path(temp) / '.env'
            command = [sys.executable, script, 'init']
            subprocess.run(command, check=True)
            first = env.read_bytes()
            subprocess.run(command, check=True)
            self.assertEqual(first, env.read_bytes())
            settings = dict(line.split('=', 1) for line in first.decode().splitlines()
                            if line and not line.startswith('#'))
            keys = ['SYSTEM_AES_KEY', 'JWT_SECRET', 'SYSTEM_SIGNING_KEY',
                    'DB_PASSWORD', 'REDIS_PASSWORD']
            self.assertEqual(len(set(settings[k] for k in keys)), len(keys))
            for k in keys:
                self.assertRegex(settings[k], r'^[a-f0-9]{64}$')

    def test_wiki_agent_scope_and_tools(self):
        calls = {}

        def fake_api(route, body=None):
            calls[route] = body
            if route == '/knowledge-bases':
                return {'data': {'id': 'demo-kb'}}
            if route == '/agents/builtin-wiki-researcher':
                return {'data': {'config': {}}}
            self.assertEqual(route, '/agents')
            return {'data': {'name': 'demo-agent', 'id': 'agent-id'}}

        for rerank in (None, 'rerank'):
            make(fake_api, 'demo', 'chat', 'embedding', rerank)
            cfg = calls['/agents']['config']
            self.assertEqual(cfg['knowledge_bases'], ['demo-kb'])
            self.assertFalse(cfg['web_search_enabled'])
            self.assertIn('wiki_search', cfg['allowed_tools'])
            self.assertEqual('search_knowledge' in cfg['allowed_tools'], bool(rerank))
            strategy = calls['/knowledge-bases']['indexing_strategy']
            for mode in ('keyword_enabled', 'vector_enabled', 'wiki_enabled'):
                self.assertTrue(strategy[mode])
