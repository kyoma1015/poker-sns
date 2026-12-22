// Exact HU showdown counts, by board rank multiset and disjoint flush events.
// No policy, RNG, tables, files or approximations. Card ID: rank*4+suit.
#include <algorithm>
#include <array>
#include <cstdint>

namespace {
constexpr int C[5][5]={{1,0,0,0,0},{1,1,0,0,0},{1,2,1,0,0},
                       {1,3,3,1,0},{1,4,6,4,1}};
uint64_t encode(std::array<int,6> values) {
    uint64_t out=0; for(int x:values) out=out*15+x; return out;
}
int straight(unsigned bits) {
    for(int h=14;h>=6;--h) if((bits&(31u<<(h-4)))==(31u<<(h-4))) return h;
    return (bits&0x403cu)==0x403cu ? 5 : 0;
}
uint64_t no_flush(const int* counts) {
    unsigned mask=0; int quad=0,triple=0,pair=0,p1=0,p2=0;
    for(int r=14;r>=2;--r) {
        if(counts[r]) mask|=1u<<r;
        if(counts[r]==4) quad=r;
        if(!triple&&counts[r]>=3) triple=r;
        if(counts[r]>=2) { if(!p1) p1=r; else if(!p2) p2=r; }
    }
    if(quad) { int k=14; while(k==quad||!counts[k]) --k; return encode({7,quad,k,0,0,0}); }
    if(triple) for(int r=14;r>=2;--r) if(r!=triple&&counts[r]>=2) {pair=r;break;}
    if(triple&&pair) return encode({6,triple,pair,0,0,0});
    int st=straight(mask); if(st) return encode({4,st,0,0,0,0});
    if(triple) {std::array<int,6> a{3,triple,0,0,0,0};int k=2;
        for(int r=14;r>=2&&k<4;--r) if(r!=triple&&counts[r]) a[k++]=r; return encode(a);}
    if(p2) {int k=14;while(k==p1||k==p2||!counts[k])--k;return encode({2,p1,p2,k,0,0});}
    if(p1) {std::array<int,6> a{1,p1,0,0,0,0};int k=2;
        for(int r=14;r>=2&&k<5;--r)if(r!=p1&&counts[r])a[k++]=r;return encode(a);}
    std::array<int,6>a{};int k=1;for(int r=14;r>=2&&k<6;--r)if(counts[r])a[k++]=r;return encode(a);
}
uint64_t flush(unsigned mask) {
    int st=straight(mask);if(st)return encode({8,st,0,0,0,0});
    std::array<int,6> a{5,0,0,0,0,0};int k=1;
    for(int r=14;r>=2&&k<6;--r)if(mask&(1u<<r))a[k++]=r;
    return encode(a);
}
int outcome(uint64_t a,uint64_t b) {return a>b ? 0 : a==b ? 1 : 2;}
struct Population {
    unsigned avail[15]{}, masks[2][4]{};
    int num[15]{}, board[15]{}, holes[2][15]{}, suits[2][4]{};
    int ranks[5]{};
    uint64_t tally[3]{}, population=0;
    bool ok=true;
    // A rank multiset contributes product C(available[r],board[r]). First
    // credit that entire multiplicity to rank-only comparison. For a fixed
    // suit and exact selected suit-rank subset, the count is independently
    // product C(available[r]-has_suit[r],board[r]-selected[r]). Correct only
    // the disjoint events that can produce a flush for either hand.
    void settle(int size,uint64_t multiplicity) {
        int a[15],b[15]; for(int i=2;i<=14;++i){a[i]=board[i]+holes[0][i];b[i]=board[i]+holes[1][i];}
        uint64_t base[2]={no_flush(a),no_flush(b)};
        int result=outcome(base[0],base[1]);
        tally[result]+=multiplicity;population+=multiplicity;
        uint64_t corrected=0;
        // Five cards cannot contain >=3 cards in two distinct suits. Since
        // neither player has >2 hole cards, every possible flush is confined
        // to exactly one such board-suit event. Distinct events are disjoint.
        for(int s=0;s<4;++s) {
            int need=5-std::max(suits[0][s],suits[1][s]);
            if(need>size)continue;
            for(unsigned part=1;part<(1u<<size);++part) {
                int cards=__builtin_popcount(part);if(cards<need)continue;
                unsigned mask=0; uint64_t weight=1;
                for(int j=0;j<size;++j) {
                    int r=ranks[j];bool available=(avail[r]>>s)&1u,selected=(part>>j)&1u;
                    if(selected&&!available){weight=0;break;}
                    int picks=board[r]-int(selected),capacity=num[r]-int(available);
                    if(picks<0||picks>capacity){weight=0;break;}
                    weight*=C[capacity][picks];
                    if(selected)mask|=1u<<r;
                }
                if(!weight)continue;
                if(weight>multiplicity-corrected||weight>tally[result]){ok=false;return;}
                corrected+=weight;
                uint64_t values[2]={base[0],base[1]};
                for(int p=0;p<2;++p)if(cards+suits[p][s]>=5)
                    values[p]=std::max(values[p],flush(mask|masks[p][s]));
                tally[result]-=weight;tally[outcome(values[0],values[1])]+=weight;
            }
        }
    }
    void visit(int rank,int left,int size,uint64_t multiplicity) {
        if(!ok)return;
        if(!left){settle(size,multiplicity);return;}
        if(rank>14)return;
        for(int n=0;n<=std::min(left,num[rank]);++n) {
            board[rank]=n;if(n)ranks[size]=rank;
            visit(rank+1,left-n,size+(n!=0),multiplicity*C[num[rank]][n]);
        }
        board[rank]=0;
    }
};
}
extern "C" int rank_population_exact(const int* private_cards,uint64_t* out) {
    if(!private_cards||!out)return -1;
    Population p;for(int r=2;r<=14;++r){p.avail[r]=15;p.num[r]=4;}
    for(int i=0;i<4;++i){int c=private_cards[i];if(c<0||c>=52)return -2;
        int r=c/4+2,s=c%4;if(!(p.avail[r]&(1u<<s)))return -2;
        p.avail[r]&=~(1u<<s);--p.num[r];++p.holes[i/2][r];++p.suits[i/2][s];p.masks[i/2][s]|=1u<<r;}
    p.visit(2,5,0,1);
    if(!p.ok||p.population!=1712304||p.tally[0]+p.tally[1]+p.tally[2]!=p.population)return -3;
    for(int i=0;i<3;++i)out[i]=p.tally[i];return 0;
}
