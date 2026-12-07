import io, json, sys, os, urllib.error
from unittest import mock
sys.path.insert(0, sys.argv[1])
os.environ["MODEL_ID"] = "gemini-3.5-flash-lite"
os.environ["GEMINI_SECRET_ARN"] = "arn:aws:secretsmanager:us-east-1:000000000000:secret:simplechat/gemini-api-key"
import index

class Ctx: invoked_function_arn = "arn:aws:lambda:us-east-1:000000000000:function:simplechat-chat"
captured = {}
class Resp:
    def __init__(s, b): s.b = b
    def read(s): return s.b
    def __enter__(s): return s
    def __exit__(s, *a): pass
def fake_urlopen(req, timeout):
    captured["url"] = req.full_url; captured["hdr"] = dict(req.header_items()); captured["body"] = json.loads(req.data)
    return Resp(json.dumps({"candidates":[{"content":{"parts":[{"text":"Hello there"}]},"finishReason":"STOP"}],
        "usageMetadata":{"promptTokenCount":12,"candidatesTokenCount":3,"totalTokenCount":15},"modelVersion":"gemini-3.5-flash-lite"}).encode())
sm = mock.MagicMock(); sm.get_secret_value.return_value = {"SecretString": "KEY123\n"}
def fake_client(name, **kw): return sm if name == "secretsmanager" else mock.MagicMock()

with mock.patch("index.boto3.client", side_effect=fake_client), mock.patch("index.urllib.request.urlopen", side_effect=fake_urlopen):
    ev = {"body": json.dumps({"message":"Hi","conversationHistory":[{"role":"user","content":"a"},{"role":"assistant","content":"b"}]})}
    r = index.lambda_handler(ev, Ctx()); b = json.loads(r["body"])
    assert r["statusCode"] == 200 and b["response"] == "Hello there", r
    assert [c["role"] for c in captured["body"]["contents"]] == ["user","model","user"]
    assert captured["body"]["generationConfig"]["maxOutputTokens"] == 512
    assert captured["hdr"].get("X-goog-api-key") == "KEY123"
    assert captured["url"].endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert b["conversationHistory"][-1] == {"role":"assistant","content":"Hello there"}
    # second call reuses cached key
    index.lambda_handler(ev, Ctx()); assert sm.get_secret_value.call_count == 1
    # 429 -> 500 with logged code
    def err(req, timeout): raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, io.BytesIO(b'{"error":"quota"}'))
    with mock.patch("index.urllib.request.urlopen", side_effect=err):
        r = index.lambda_handler(ev, Ctx()); assert r["statusCode"] == 500
    # bad request still 400
    assert index.lambda_handler({"body":"{}"}, Ctx())["statusCode"] == 400
print("ALL TESTS PASSED")
