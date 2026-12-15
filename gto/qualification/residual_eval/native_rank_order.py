"""Map native lexicographic rank vectors to exact board-local integer ranks."""


def order(ranked):
    pairs=[]
    for rank,hole in ranked:
        if type(rank) not in (list,tuple) or not 1<=len(rank)<=16 or any(type(x) is not int for x in rank):
            raise ValueError('native integer showdown rank vector required')
        pairs.append((tuple(rank),hole))
    if not pairs or len(pairs)>1081:
        raise ValueError('bounded nonempty native board ranks')
    pairs.sort()
    holes=[];ranks=[];previous=None;ordinal=-1
    for rank,hole in pairs:
        if previous!=rank:ordinal+=1;previous=rank
        holes.append(hole);ranks.append(ordinal)
    return tuple(holes),tuple(ranks)
