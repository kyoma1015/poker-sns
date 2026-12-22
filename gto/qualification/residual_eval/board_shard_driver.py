"""Bounded native board batches -> exact ordered receipt stream, read-only."""
from . import board_shard_contract as c
from .board_shard_stream import compose_stream


def run_batches(evaluate_range, *, expected_digest, verify, check, start=0,
                board_limit=c.TOTAL, batch_size=256, max_batches=64):
    """Consume short batches without skipping unvisited indices or trusting hashes.

    evaluate_range(start, count) returns the native adapter's aggregate result.
    Caller supplies independent verification and a whole-process watchdog.
    No resume state or receipt is published on error.
    """
    if not all(map(callable,(evaluate_range,verify,check))):
        raise ValueError('explicit evaluator, verifier and watchdog guard required')
    if (type(expected_digest) is not str or not expected_digest or
        any(type(x) is not int for x in (start,board_limit,batch_size,max_batches)) or
        not 0<=start<c.TOTAL or not 1<=board_limit<=c.TOTAL-start or
        not 1<=batch_size<=c.MAX_BOARDS or not 1<=max_batches<=c.TOTAL):
        raise ValueError('bounded native board schedule required')
    def guard():
        if check() is not True:raise ValueError('native board schedule guard failed')
        return True
    cursor=start;end=start+board_limit;calls=0;reason='batch_limit';plan=None
    def fetch():
        nonlocal calls,plan
        guard();count=min(batch_size,end-cursor)
        r=evaluate_range(cursor,count);calls+=1;guard()
        if not isinstance(r,dict) or r.get('policy_digest')!=expected_digest:
            raise ValueError('native policy identity changed')
        p=c.checked_plan(r['board_plan'])
        if plan is None:plan=p
        elif p!=plan:raise ValueError('native board plan changed')
        done=r['boards_integrated'];receipt=r['board_shard']
        if (type(done) is not int or not 0<=done<=count or
            type(r['rank_evaluations']) is not int or r['rank_evaluations']!=1081*done):
            raise ValueError('native board work accounting')
        if done==0:
            if receipt is not None:raise ValueError('zero work receipt')
        elif (not isinstance(receipt,dict) or receipt.get('start')!=cursor or
              receipt.get('stop')!=cursor+done):
            raise ValueError('native board range mismatch')
        return done,receipt
    first=fetch()
    def receipts():
        nonlocal cursor,reason
        done,receipt=first
        while True:
            if not done:reason='no_progress';break
            yield receipt
            cursor+=done
            if cursor==end:reason='range_complete';break
            if calls>=max_batches:break
            done,receipt=fetch()
    result=compose_stream(plan,receipts(),verify=verify,check=guard)
    if result['boards_integrated']!=cursor-start:raise ValueError('native stream accounting')
    guard()
    return dict(result,policy_digest=expected_digest,next_board=cursor,
                batch_calls=calls,stop_reason=reason,full_native_BR_upper=None)


def evaluate_native(native,game,policy,q,*,expected_digest,verify_unchanged,
                    verify,check,seconds_per_batch=15.,board_order=None,
                    verify_rank_suit_equivariance=None,**schedule):
    """Opt-in connection to the existing native all-in board adapter only."""
    from . import allin_board_batch as b
    if not callable(verify_unchanged) or not callable(check) or not callable(verify):
        raise ValueError('explicit native witnesses required')
    def guard():
        return (check() is True and policy.policy_digest==expected_digest and
                verify_unchanged() is True)
    if board_order is None:board_order=b.LEGACY_ORDER
    native_rank_calls=0;kernel_evaluations=0
    def evaluate_range(start,count):
        nonlocal native_rank_calls,kernel_evaluations
        result=b.evaluate(native,game,policy,q,expected_digest=expected_digest,
            verify_unchanged=guard,start_board=start,max_boards=count,seconds=seconds_per_batch,
            board_order=board_order,verify_rank_suit_equivariance=verify_rank_suit_equivariance)
        if board_order!=b.LEGACY_ORDER:
            native_rank_calls+=result['native_rank_calls'];kernel_evaluations+=result['kernel_evaluations']
        return result
    result=run_batches(evaluate_range,expected_digest=expected_digest,verify=verify,
                       check=guard,**schedule)
    if board_order!=b.LEGACY_ORDER:
        result.update(board_order=board_order,native_rank_calls=native_rank_calls,kernel_evaluations=kernel_evaluations)
    return result
