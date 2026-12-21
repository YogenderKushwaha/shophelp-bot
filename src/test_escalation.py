from escalation import check_before_answering

# (message, should it escalate?)
cases = [
    ("Let me talk to a person", True),
    ("I want to speak to a manager", True),
    ("Is there a live agent I can chat with?", True),
    ("This is ridiculous, my order is late", True),
    ("WHERE IS MY ORDER", True),
    ("I am so angry, this is the third time my order is late!", True),
    ("Can I return a mattress?", False),
    ("How long does a refund take?", False),
    ("Do you ship to Canada?", False),
    ("What are your Sunday store hours?", False),
    ("How do I cancel my order?", False),
]

passed = 0
for message, expected in cases:
    reason = check_before_answering(message)
    got = reason is not None
    status = "PASS" if got == expected else "FAIL"
    passed += got == expected
    print(f"{status}  expected={expected!s:<5} got={reason}  | {message}")

print(f"\n{passed}/{len(cases)} passed")