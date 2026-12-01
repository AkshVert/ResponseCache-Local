ResponseCache Local

A dependency-free Python 3.10+ SQLite cache for saved LLM responses. Exact request matching uses canonical JSON and SHA-256, with expiry, replacement and persistent storage. No provider API is called.

Quick start

python -m response_cache put request.json response.json --ttl 3600
python -m response_cache get request.json
python -m response_cache purge
python -m unittest discover -s tests -v
Optional installation: python -m pip install . then use response-cache instead of python -m response_cache.

Integration
from response_cache import Cache
cache = Cache('cache.sqlite3')
request = {'model': 'demo', 'messages': [{'role': 'user', 'content': 'Hello'}], 'temperature': 0}
result = cache.get(request)
if not result['hit']:
    # Replace this example with your provider call.
    cache.put(request, {'answer': 'Hello!'}, ttl=300)
Include all response-affecting parameters, provider, model revision and tenant scope in the request key. Only cache requests where reuse is acceptable. Responses are stored in plaintext; do not use for sensitive or shared workloads without access controls. No semantic matching, automatic provider calls, size eviction or distributed locking. Expired entries are ignored until purged. CLI exits 0 on success, 1 on miss, 2 on invalid input or storage error.

CI runs unit tests on Python 3.10 and 3.12.
