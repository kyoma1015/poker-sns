"""Explicit adapter for existing raise-on-mismatch immutable-state verifiers."""
def strict_witness(check):
    if not callable(check):raise ValueError('trusted immutable-state verifier required')
    def verified():
        result=check() # Exceptions propagate; never turn a skipped check into PASS.
        if result is not None and result is not True:raise ValueError('immutable-state witness refused')
        return True
    return verified
