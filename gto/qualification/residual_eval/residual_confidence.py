"""Isolated fixed-policy residual CI; no policy execution, IO or optimizer.

Empirical Bernstein: Maurer/Pontil (2009), arXiv:0907.3740 Theorem 4,
apply one-sided bound to X and 1-X with delta/2. Bonferroni over declared
cells and finite looks permits stopping ONLY at those looks. Each cell needs
IID residual draws from a fixed distribution; no BR/uniform-policy guarantee.
"""
from fractions import Fraction as F
from decimal import Decimal, Context, ROUND_CEILING
from . import rational_wire


def number(x):
    if isinstance(x,bool):raise ValueError('finite exact scalar')
    try:return rational_wire.parse(x)
    except (ValueError,TypeError,OverflowError,ZeroDivisionError):raise ValueError('finite exact scalar') from None


def radius_upper(variance,n,delta,method):
    # Positive operations round upward. ln/sqrt are correctly rounded Decimal
    # operations; one successor encloses their rounding independently of mode.
    c=Context(prec=80,rounding=ROUND_CEILING)
    def d(q):q=F(q);return c.divide(Decimal(q.numerator),Decimal(q.denominator))
    arg=d((4 if method=='empirical_bernstein' else 2)/delta)
    log=c.ln(arg).next_plus(c)
    if method=='hoeffding':return F(c.sqrt(c.divide(log,c.create_decimal(2*n))).next_plus(c))
    rad=c.sqrt(c.divide(c.multiply(c.multiply(c.create_decimal(2),d(variance)),log),c.create_decimal(n))).next_plus(c)
    linear=c.divide(c.multiply(c.create_decimal(7),log),c.create_decimal(3*(n-1)))
    return F(c.add(rad,linear).next_plus(c))


def normalized_moments(xs,a,b):
    """Exact bounded-grid fast path; non-grid rational inputs retain old law.

    Native RB draws are already unbiased-rounded onto 2^-20 BB. Compute
    sufficient statistics with bounded integers before the two rational
    normalizations, avoiding per-sample Fraction subtraction/squaring.
    """
    scale=1<<20;n=len(xs)
    if n<2 or a>=b:raise ValueError('defined sample moments')
    total=squares=0
    for x in xs:
        d=x.denominator
        if scale%d:break
        grid=x.numerator*(scale//d)
        total+=grid;squares+=grid*grid
    else:
        mean=(F(total,n*scale)-a)/(b-a)
        variance=F(n*squares-total*total,n*(n-1)*scale*scale)/(b-a)**2
        return mean,variance
    ys=[(x-a)/(b-a) for x in xs];mean=sum(ys,F(0))/n
    return mean,sum((x-mean)**2 for x in ys)/(n-1)


def enclose(samples,*,support,terminal_contribution,residual_mass,family_delta,family_cells,looks,method='empirical_bernstein',report_variance=False):
    a,b=map(number,support);t,r,delta=map(number,(terminal_contribution,residual_mass,family_delta))
    if not a<b or not 0<=r<=1 or not 0<delta<1:raise ValueError('declared physical support/mass/family error')
    if type(family_cells) is not int or family_cells<1:raise ValueError('positive predeclared family')
    if (not isinstance(looks,(list,tuple)) or not looks or any(type(x) is not int or x<2 for x in looks)
        or tuple(sorted(set(looks)))!=tuple(looks)):raise ValueError('predeclared unique increasing looks')
    if method not in ('hoeffding','empirical_bernstein'):raise ValueError('one predeclared method; no posthoc minimum')
    xs=tuple(map(number,samples));n=len(xs)
    if r==0:
        if xs:raise ValueError('do not sample exact terminal cell')
        return dict(interval=[rational_wire.text(t),rational_wire.text(t)],interval_width='0',n=0,exact_terminal=True,formal_precision_cells=0)
    if n not in looks:raise ValueError('stopping at an undeclared look')
    if any(not a<=x<=b for x in xs):raise ValueError('sample outside certified support')
    mean,variance=normalized_moments(xs,a,b)
    local_delta=delta/(family_cells*len(looks));rad=radius_upper(variance,n,local_delta,method)
    lo=max(F(0),mean-rad);hi=min(F(1),mean+rad)
    lower=t+r*(a+(b-a)*lo);upper=t+r*(a+(b-a)*hi)
    result=dict(interval=[rational_wire.text(lower),rational_wire.text(upper)],interval_width=rational_wire.text(upper-lower),
        estimate=rational_wire.text(t+r*(a+(b-a)*mean)),residual_mass=rational_wire.text(r),n=n,
        method=method,family_delta=str(delta),family_cells=family_cells,looks=list(looks),local_delta=str(local_delta),
        exact_terminal=False,scope='fixed-policy conditional residual IID law; NOT uniform BR',
        native_CDF_execution_error_upper=None,formal_precision_cells=0)
    if report_variance:result['normalized_sample_variance']=rational_wire.text(variance)
    return result

def verify_moments(point,*,support,terminal_contribution,residual_mass):
    """Recompute the reported interval from aggregate moments, not raw samples.

    This proves arithmetic consistency only, not provenance of the moments.
    """
    a,b=map(number,support);t,r=map(number,(terminal_contribution,residual_mass))
    n=point['n'];delta=number(point['local_delta']);variance=number(point['normalized_sample_variance'])
    if type(n) is not int or n<2 or not a<b or not 0<r<=1 or not 0<delta<1:
        raise ValueError('invalid moment identity')
    mean=((number(point['estimate'])-t)/r-a)/(b-a)
    if not 0<=mean<=1 or not 0<=variance<=F(n,n-1)*mean*(1-mean):
        raise ValueError('impossible bounded sample moments')
    method=point['method']
    if method not in ('empirical_bernstein','hoeffding'):raise ValueError('unknown moment method')
    rad=radius_upper(variance,n,delta,method)
    lo=t+r*(a+(b-a)*max(F(0),mean-rad))
    hi=t+r*(a+(b-a)*min(F(1),mean+rad))
    if list(map(number,point['interval']))!=[lo,hi] or number(point['interval_width'])!=hi-lo:
        raise ValueError('confidence interval inconsistent with reported moments')
