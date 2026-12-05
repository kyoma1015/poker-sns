"""Lossless N-player snapshot loading with shared immutable information keys.
No information abstraction, row cap, probability, optimizer or RNG changes.
Original source files/digests remain untouched. JSON strings are interned only
within one load's lifetime; no process-global growing intern table is used.
"""
import gzip,json
from pathlib import Path


def load(path):
    pool={}
    opener=gzip.open if Path(path).suffix=='.gz' else open
    with opener(path,'rt') as stream:return _Reader(stream,pool).read()


class _Reader:
    """Bounded input buffer, standard JSON scalar decoder, no whole-file text.

    Containers are built once and immutable strings shared during parsing. The
    buffer bound is one scalar token plus 64KiB; numerical values are never cast.
    """
    def __init__(self,stream,pool,chunk=65536):
        self.stream,self.pool,self.chunk=stream,pool,chunk
        self.text='';self.pos=0;self.eof=False;self.decoder=json.JSONDecoder()
    def more(self):
        self.text=self.text[self.pos:];self.pos=0
        part=self.stream.read(self.chunk);self.text+=part;self.eof=not part
    def peek(self):
        while True:
            while self.pos<len(self.text) and self.text[self.pos] in ' \r\n\t':self.pos+=1
            if self.pos<len(self.text):return self.text[self.pos]
            if self.eof:return ''
            self.more()
    def fail(self):raise ValueError('malformed streamed JSON checkpoint')
    def token(self):
        while True:
            try:value,end=self.decoder.raw_decode(self.text,self.pos)
            except json.JSONDecodeError:
                if self.eof:self.fail()
                self.more();continue
            # A number at a buffer edge may continue in the next read. A scalar
            # must terminate at a JSON delimiter, whitespace, or genuine EOF.
            if end==len(self.text) and not self.eof:self.more();continue
            if end<len(self.text) and self.text[end] not in ' \r\n\t,]}:':
                if not self.eof:self.more();continue
                self.fail()
            self.pos=end
            return self.pool.setdefault(value,value) if isinstance(value,str) else value
    def value(self):
        c=self.peek()
        if c=='{':
            self.pos+=1;out={}
            if self.peek()=='}':self.pos+=1;return out
            while True:
                if self.peek()!='"':self.fail()
                key=self.token()
                if self.peek()!=':':self.fail()
                self.pos+=1;out[key]=self.value();end=self.peek();self.pos+=1
                if end=='}':return out
                if end!=',':self.fail()
        if c=='[':
            self.pos+=1;out=[]
            if self.peek()==']':self.pos+=1;return out
            while True:
                out.append(self.value());end=self.peek();self.pos+=1
                if end==']':return out
                if end!=',':self.fail()
        if not c:self.fail()
        return self.token()
    def read(self):
        value=self.value()
        if self.peek():self.fail()
        return value


def size(value):
    """Referenced Python storage, counting each object once (not process RSS)."""
    import sys
    seen=set()
    def walk(x):
        if id(x) in seen:return 0
        seen.add(id(x));n=sys.getsizeof(x)
        if isinstance(x,dict):n+=sum(walk(k)+walk(v) for k,v in x.items())
        elif isinstance(x,(list,tuple,set)):n+=sum(walk(v) for v in x)
        return n
    return walk(value)
