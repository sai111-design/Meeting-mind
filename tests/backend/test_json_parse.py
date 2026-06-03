"""Quick test for JSON parsing utility."""

from backend.core.llm import parse_json_response

# Test 1: raw JSON
r = parse_json_response('{"summary": "test", "topics": ["a"]}')
assert r == {"summary": "test", "topics": ["a"]}, f"Test 1 failed: {r}"
print("Test 1 (raw JSON): OK")

# Test 2: markdown code block
r = parse_json_response('Here is the result:\n```json\n[{"decision": "use React"}]\n```\n')
assert r == [{"decision": "use React"}], f"Test 2 failed: {r}"
print("Test 2 (markdown block): OK")

# Test 3: embedded JSON with surrounding text
r = parse_json_response('The answer is: {"summary": "hello", "topics": []} end.')
assert r == {"summary": "hello", "topics": []}, f"Test 3 failed: {r}"
print("Test 3 (embedded JSON): OK")

# Test 4: empty array
r = parse_json_response("[]")
assert r == [], f"Test 4 failed: {r}"
print("Test 4 (empty array): OK")

# Test 5: JSON with whitespace
r = parse_json_response('  \n  [{"question": "Why?", "raised_by": null}]  \n')
assert r == [{"question": "Why?", "raised_by": None}], f"Test 5 failed: {r}"
print("Test 5 (whitespace): OK")

# Test 6: invalid JSON raises ValueError
try:
    parse_json_response("not json at all")
    assert False, "Test 6 should have raised ValueError"
except ValueError:
    print("Test 6 (invalid JSON): OK")

print("\nAll JSON parsing tests passed!")
