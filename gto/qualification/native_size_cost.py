"""Exact native preflop prefix expansion costs, NEVER an action-quality bound.

Enumerate all root actions and all first responses. Count the next legal
response masks without expanding later streets. This is a strict lower bound
on full public-tree/solver expansion cost, independent of private ranks. No
utility/CF estimate is supplied, so omitted-size error remains UNKNOWN.
"""
import hashlib
from pathlib import Path
from gto.native.training import NativeGame


def ledger(native,represented,*,stacks=(100,100),holes=(0,5,10,15)):
    if len(stacks)!=2 or len(holes)!=4 or len(set(holes))!=4:raise ValueError('HU native prefix shape')
    represented=tuple(represented)
    if len(set(represented))!=len(represented):raise ValueError('unique represented actions')
    game=NativeGame(list(stacks))
    def state(history):
        s=native.NativeState(game)
        for card in holes:s.apply_action(card)
        for action in history:
            if s.is_terminal() or s.is_chance_node() or action not in s.legal_actions():raise ValueError('native legal preflop history')
            s.apply_action(action)
        return s
    def response(s):
        if s.is_terminal() or s.is_chance_node() or s.audit()['round']!=0:return []
        return list(s.legal_actions())
    root=state([]);actions=list(root.legal_actions())
    if not set(represented)<=set(actions):raise ValueError('represented action not native legal')
    rows=[]
    for action in actions:
        first=state([action]);responses=response(first);later=[]
        for reply in responses:
            child=state([action,reply]);legal=response(child)
            later.append(dict(action=reply,next_response_actions=len(legal),next_response_actor=(child.current_player() if legal else None)))
        # Root child, first-response children, and next-response children only.
        # Chance/terminal leaves are counted as public history nodes, no future
        # chance expansion is silently claimed complete.
        rows.append(dict(action=action,raise_to_chips=action-2 if action>=3 else None,
            raise_to_BB=(action-2)/2 if action>=3 else None,
            represented=action in represented,
            first_response_actions=len(responses),
            first_response_actor=first.current_player() if responses else None,
            third_action_histories=sum(r['next_response_actions'] for r in later),
            public_prefix_nodes_depth3=1+len(responses)+sum(r['next_response_actions'] for r in later),
            response_rows=later,omitted_size_error_upper=None,
            fixed_candidate_CF_value=None))
    return dict(native_binary_SHA=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),
        source_SHA=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),stacks_chips=list(stacks),BB_chips=2,
        legal_root_actions=len(actions),represented_root_actions=len(represented),omitted_root_actions=len(set(actions)-set(represented)),
        rows=rows,total_prefix_nodes_depth3=1+sum(r['public_prefix_nodes_depth3'] for r in rows),
        full_tree_cost_known=False,all_streets_error_upper=None,full_native_BR_upper=None,
        scope='exact native preflop public history prefix cost only; no policy quality, EV or omitted-size proof',formal_pass=False)
