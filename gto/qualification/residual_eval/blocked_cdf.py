"""Exact collision-free fallback for a precomputed integer opponent CDF."""
from bisect import bisect_right
from collections import OrderedDict


class FilteredCDF:
    def __init__(self,source,own,check):
        if len(own)!=2 or own[0]==own[1]:raise ValueError('distinct own cards required')
        items=[];cdf=[];previous=total=0
        if len(source.items)!=len(source.cdf):raise ValueError('source CDF shape')
        for i,(pair,end) in enumerate(zip(source.items,source.cdf)):
            if i%64==0:check()
            if type(end) is not int or end<previous:raise ValueError('integer CDF order')
            weight=end-previous;previous=end
            if weight and own[0] not in pair and own[1] not in pair:
                total+=weight;items.append(pair);cdf.append(total)
        check()
        if previous!=source.total or not total:raise ValueError('positive compatible mass required')
        self.items=tuple(items);self.cdf=tuple(cdf);self.total=total

    def draw(self,rng):
        return self.items[bisect_right(self.cdf,rng.randrange(self.total))]


class CollisionFallback:
    """Bounded attempts then exact conditional draw; no discarded own hands."""
    def __init__(self,max_entries=16,attempts=16):
        if type(max_entries) is not int or not 1<=max_entries<=16:raise ValueError('bounded cache')
        if type(attempts) is not int or not 1<=attempts<=16:raise ValueError('bounded collision attempts')
        self.rows=OrderedDict();self.max_entries=max_entries;self.attempts=attempts

    def draw(self,source,own,rng,check):
        key=(id(source),tuple(own))
        check()
        entry=self.rows.get(key)
        if entry is not None and entry[0] is source:
            self.rows.move_to_end(key)
            return entry[1].draw(rng)
        for _ in range(self.attempts):
            check();other=source.draw(rng)
            if own[0] not in other and own[1] not in other:return other
        filtered=FilteredCDF(source,own,check)
        self.rows[key]=(source,filtered)
        if len(self.rows)>self.max_entries:self.rows.popitem(last=False)
        check()
        return filtered.draw(rng)
