"""Bounded next-stage planning, never a convergence or compression guarantee."""
import math

def settings(study):
    if study=='capacity':return dict(prefix='capacity-quality-v2',plan='capacity_restore_pins.json',targets=[90,300],wall=1500,namespace=202612110000,final_reserve=240)
    if study!='acceleration':raise ValueError('explicit study namespace')
    return dict(prefix='release-acceleration-v1',plan='acceleration_restore_pins.json',targets=[300,900,1800,3600],wall=4800,namespace=202612180000,final_reserve=600)

def next_archive_estimate(current,previous):
    if type(current) is not int or current<=0 or type(previous) is not int or previous<=0:raise ValueError('positive archive observations')
    # Observed multiplicative growth with 25% margin, bounded below by1.25.
    # This is planning evidence only. The byte-capped sink remains authoritative.
    return math.ceil(current*max(1.25,current/previous)*1.25)+4*1024**2
