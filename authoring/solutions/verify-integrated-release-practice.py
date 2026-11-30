def release_gate(checks):
    required={"tests","persistence","model_parity","citation_support","rollback"}
    failed=sorted(k for k in required if checks.get(k) is not True)
    return {"passed":not failed,"missing_or_failed":failed}
