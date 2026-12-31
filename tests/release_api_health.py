#!/usr/bin/env python3
"""Only release-control tests: every HTTP response/time source is injected."""
import io
import json
import sys
import unittest
import tempfile
import contextlib
from unittest.mock import patch
from email.message import Message
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from verify_release_api import API, ORIGIN, PATHS, USER_AGENT, NoRedirect, verify, main

SHA = 'a' * 40


class Clock:
    now = 0
    def __call__(self): return self.now
    def sleep(self, seconds): self.now += seconds


class Response:
    def __init__(self, body=b'', status=200, headers=None):
        self.status = status
        self.headers = Message()
        for k, v in (headers or {}).items(): self.headers[k] = v
        self.body = io.BytesIO(body)
    def read(self, size): return self.body.read(size)
    def __enter__(self): return self
    def __exit__(self, *args): pass


def good(request):
    if request.method == 'GET':
        # Real production marker semantics:legacy release label,Main+Git SHA.
        return Response(json.dumps({'release':'v2-production-parity-mobile-2026-11-06-r23',
                                    'branch':'main','commit':SHA}).encode(), headers={'Content-Type':'application/json; charset=utf-8'})
    return Response(status=204, headers={'Access-Control-Allow-Origin':ORIGIN,
        'Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'Content-Type, Accept',
        'Vary':'Origin','Cache-Control':'no-store'})


class GateTests(unittest.TestCase):
    def run_gate(self, handler=good, timeout=3):
        clock=Clock();calls=[];test=self
        class Opener:
            def open(self, request, timeout):
                test.assertIn(request.method, ('GET','OPTIONS'))
                test.assertIsNone(request.data)
                test.assertTrue(request.full_url.startswith(API+'/'))
                test.assertGreater(timeout, 0);test.assertLessEqual(timeout, 10)
                test.assertIsNone(request.get_header('Authorization'))
                test.assertIsNone(request.get_header('Cookie'))
                test.assertEqual(request.get_header('User-agent'), USER_AGENT)
                test.assertEqual(USER_AGENT, 'MrSewingReleaseVerifier/1.0 (+https://mrsewingfashion.com/)')
                calls.append(request)
                return handler(request)
        serial=iter(range(1000))
        report=verify(SHA,timeout=timeout,interval=1,opener=Opener(),clock=clock,
                      sleep=clock.sleep,nonce=lambda:str(next(serial)))
        return report,calls,clock

    def test_success_exact_protocol_and_cache_busting(self):
        result,calls,_=self.run_gate()
        self.assertEqual(result['status'],'PASS')
        self.assertEqual([(r.method,urlsplit(r.full_url).path)for r in calls],
                         [('GET','/build-info.json'),*[('OPTIONS',p)for p in PATHS],('GET','/build-info.json')])
        self.assertEqual(len({parse_qs(urlsplit(r.full_url).query)['release_health'][0]for r in calls}),4)
        for r in calls:
            self.assertIn('no-cache',r.get_header('Cache-control'))
            if r.method=='OPTIONS':
                self.assertEqual(r.get_header('Origin'),ORIGIN)
                self.assertEqual(r.get_header('Access-control-request-method'),'POST')
                self.assertEqual(r.get_header('Access-control-request-headers'),'content-type')
        self.assertEqual(result['realSubmissions'],0)
        self.assertFalse(result['emailDeliveryVerified'])

    def test_wrong_commit_branch_preview_bad_json_or_oversize_fail(self):
        for patch in [{'commit':'b'*40},{'branch':'preview'},{'preview':True}]:
            with self.subTest(patch=patch):
                def handler(r):
                    marker={'branch':'main','commit':SHA,**patch}
                    return Response(json.dumps(marker).encode(),headers={'Content-Type':'application/json'})
                self.assertEqual(self.run_gate(handler)[0]['status'],'FAIL')
        for body in [b'not json',b'[]',b'{}',b' '*16385]:
            with self.subTest(bodyBytes=len(body)):
                self.assertEqual(self.run_gate(lambda r:Response(body,headers={'Content-Type':'application/json'}))[0]['status'],'FAIL')

    def test_http_errors_redirects_and_html_fail(self):
        for status in [200,301,302,403,404,503]:
            with self.subTest(status=status):
                handler=(lambda r:Response(b'<html>not a marker</html>',headers={'Content-Type':'text/html'})) if status==200 else (lambda r:Response(status=status))
                self.assertEqual(self.run_gate(handler)[0]['status'],'FAIL')
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://foreign.invalid'))
        def error(r):raise HTTPError(r.full_url,503,'unavailable',{},None)
        self.assertEqual(self.run_gate(error)[0]['status'],'FAIL')

    def test_each_preflight_requires_exact_cors_and_freshness(self):
        mutations=[('Access-Control-Allow-Origin',None),('Access-Control-Allow-Origin','*'),
            ('Access-Control-Allow-Origin','https://foreign.invalid'),('Access-Control-Allow-Origin',ORIGIN+', '+ORIGIN),
            ('Access-Control-Allow-Methods','GET, OPTIONS'),('Access-Control-Allow-Headers','Accept'),
            ('Vary','Accept'),('Cache-Control','public, max-age=300'),('Age','60')]
        for path in PATHS:
            for name,value in mutations:
                with self.subTest(path=path,name=name,value=value):
                    def handler(r):
                        response=good(r)
                        if r.method=='OPTIONS'and urlsplit(r.full_url).path==path:
                            if name in response.headers:del response.headers[name]
                            if value is not None:response.headers[name]=value
                        return response
                    self.assertEqual(self.run_gate(handler)[0]['status'],'FAIL')

    def test_preview_worker_marker_or_preflight_503_fail(self):
        for path in ['/build-info.json',*PATHS]:
            def handler(r):
                response=good(r)
                if urlsplit(r.full_url).path==path:response.headers['X-Mr-Sewing-Rebuild-Preview']='1'
                return response
            self.assertEqual(self.run_gate(handler)[0]['status'],'FAIL')
        def unavailable(r):return good(r)if r.method=='GET'else Response(status=503)
        self.assertEqual(self.run_gate(unavailable)[0]['status'],'FAIL')

    def test_alias_changes_during_round_do_not_pass(self):
        reads=0
        def changed(r):
            nonlocal reads
            response=good(r)
            if r.method=='GET':
                reads+=1
                if reads%2==0:return Response(json.dumps({'branch':'main','commit':'b'*40}).encode(),headers={'Content-Type':'application/json'})
            return response
        self.assertEqual(self.run_gate(changed)[0]['status'],'FAIL')

    def test_bounded_retries_recover_only_after_complete_round(self):
        calls=0
        def propagating(r):
            nonlocal calls
            calls+=1
            return Response(status=503)if calls==1 else good(r)
        result,_,_=self.run_gate(propagating)
        self.assertEqual(result['status'],'PASS');self.assertEqual(len(result['attempts']),2)
        result,_,clock=self.run_gate(lambda r:Response(status=503))
        self.assertEqual(result['status'],'FAIL');self.assertEqual(clock.now,3)
        self.assertEqual(len(result['attempts']),3)

    def test_response_crossing_deadline_never_certifies(self):
        clock=Clock()
        class SlowOpener:
            def open(self, request, timeout):
                self_timeout=timeout
                if self_timeout != 2:raise AssertionError('Request timeout must be capped by remaining deadline')
                clock.now=3
                return good(request)
        result=verify(SHA,timeout=2,opener=SlowOpener(),clock=clock,sleep=clock.sleep)
        self.assertEqual(result['status'],'FAIL')
        self.assertEqual(len(result['attempts']),1)

    def test_cli_writes_evidence_and_failure_is_nonzero(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as folder:
            for status,code in [('PASS',0),('FAIL',1)]:
                target=Path(folder)/(status+'.json')
                with patch.object(sys,'argv',['gate','--release-sha',SHA,'--evidence',str(target)]), patch('verify_release_api.verify',return_value={'status':status}), contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(SystemExit) as exited:main()
                self.assertEqual(exited.exception.code,code)
                self.assertEqual(json.loads(target.read_text())['status'],status)

    def test_timeout_transport_and_invalid_sha_fail(self):
        for error in [TimeoutError(),URLError('timeout'),OSError('network denied')]:
            def timed_out(r):raise error
            self.assertEqual(self.run_gate(timed_out)[0]['status'],'FAIL')
        for sha in ['', 'short', 'A'*40, SHA+';echo unsafe']:
            with self.assertRaises(ValueError):verify(sha)


if __name__=='__main__':unittest.main(verbosity=2)
