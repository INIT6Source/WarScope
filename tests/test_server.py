"""Serve the dashboard on loopback with synthetic data only."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import threading
from unittest import TestCase
from unittest.mock import patch

import server


class QuietHandler(server.Handler):
    def log_message(self, *args):
        pass


class DashboardTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.thread.join()
        cls.httpd.server_close()

    def request(self, path, data=None, host='127.0.0.1:8765'):
        headers = {'Host': host, 'Origin': 'http://127.0.0.1:8765', 'Content-Type': 'application/json'}
        connection = HTTPConnection(*self.httpd.server_address, timeout=5)
        try:
            connection.request('GET' if data is None else 'POST', path,
                               body=None if data is None else json.dumps(data), headers=headers)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def test_versioned_dashboard_and_device_script(self):
        status, headers, _ = self.request('/')
        self.assertEqual(status, 302)
        status, _, body = self.request('/api/version')
        self.assertEqual(status, 200)
        version = json.loads(body)
        path = headers['Location']
        self.assertIn('dashboard-{version}-{build}-'.format(**version), path)
        status, headers, body = self.request(path)
        self.assertEqual(status, 200)
        self.assertIn(('v' + version['version']).encode(), body)
        self.assertIn(b'<script src="devices.js"></script>', body)
        self.assertIn("script-src 'self'", headers['Content-Security-Policy'])
        status, headers, body = self.request('/devices.js')
        self.assertEqual(status, 200)
        self.assertEqual(body, (Path(server.__file__).parent / 'devices.js').read_bytes())
        self.assertEqual(headers.get_content_type(), 'text/javascript')
        self.assertIn('no-store', headers['Cache-Control'])

    def test_script_does_not_expose_project_files(self):
        self.assertEqual(self.request('/devices.js', host='unrelated.invalid')[0], 403)
        self.assertEqual(self.request('/examples/device-comparison.json')[0], 404)
        self.assertEqual(self.request('/server.py')[0], 404)

    @patch.object(server, 'retrieve')
    def test_identifiers_survive_pagination_and_deduplication(self, retrieve):
        path = Path(__file__).resolve().parents[1] / 'examples' / 'device-comparison.json'
        records = json.loads(path.read_text(encoding='utf-8'))['results']
        first_page = [dict(records[0], transid=str(i)) for i in range(100)]
        retrieve.side_effect = [{'results': first_page}, {'results': [first_page[-1], *records]}]
        status, _, body = self.request('/api/uploads', {'name': 'mock', 'token': 'mock', 'limit': 0})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result['pages'], 2)
        self.assertEqual(result['results'], first_page + records)
