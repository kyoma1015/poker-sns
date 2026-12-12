// Exact integer public-board/private-card integration for 169 classes.
// Quantized class weights <= 2^24, no floating-point moment accumulation.
#include "public_chance_core.cc"
#include <random>
#include <cstdint>
#include <cstring>

using i128=__int128_t;
using u128=__uint128_t;

static int board_net(const int* board,const int* cid,const uint32_t* L,int64_t* out){
 bool used[52]{};
 for(int j=0;j<5;++j){int c=board[j];if(c<0||c>=52||used[c])return -1;used[c]=true;}
 struct H{int a,b,cl;uint64_t rank;int64_t w;};
 std::vector<H> h;h.reserve(1081);
 int64_t total=0,card[52]{};
 for(int a=0;a<52;++a)if(!used[a])for(int b=a+1;b<52;++b)if(!used[b]){
  int c=cid[a*52+b];if(c<0||c>=169||L[c]>(1u<<24))return -2;
  int cs[7]{a,b,board[0],board[1],board[2],board[3],board[4]};
  int64_t w=L[c];h.push_back({a,b,c,fast(cs),w});total+=w;card[a]+=w;card[b]+=w;
 }
 std::sort(h.begin(),h.end(),[](const H&a,const H&b){return a.rank<b.rank;});
 std::fill(out,out+169,0);
 int64_t below=0,lower_card[52]{};
 for(size_t i=0;i<h.size();){
  size_t j=i;int64_t tie=0,tie_card[52]{};
  while(j<h.size()&&h[j].rank==h[i].rank){
   auto &x=h[j++];tie+=x.w;tie_card[x.a]+=x.w;tie_card[x.b]+=x.w;
  }
  for(size_t k=i;k<j;++k){
   auto &x=h[k];int a=x.a,b=x.b;
   int64_t mass=total-card[a]-card[b]+x.w;
   int64_t win=below-lower_card[a]-lower_card[b];
   int64_t equal=tie-tie_card[a]-tie_card[b]+x.w;
   if(win<0||equal<0||win+equal>mass)return -3;
   out[x.cl]+=2*win+equal-mass;
  }
  below+=tie;for(int c=0;c<52;++c)lower_card[c]+=tie_card[c];i=j;
 }
 return 0;
}
extern "C" int integer_vector_board(const int* b,const int* cid,const uint32_t* L,int64_t* out){
 return board_net(b,cid,L,out);
}
// Two little-endian 64-bit limbs per signed sum and unsigned square sum.
// <=12*1225*2^24 per board per class, n<=2^25: both fit 128 bits.
extern "C" int integer_vector_sample(const int* cid,const uint32_t* L,uint64_t n,uint64_t seed,
                                    uint64_t* sums,uint64_t* squares){
 if(n<2||n>(1u<<25))return -1;
 for(int c=0;c<169;++c)if(L[c]>(1u<<24))return -2;
 i128 s[169]{};u128 ss[169]{};std::mt19937_64 rng(seed);
 for(uint64_t k=0;k<n;++k){
  int d[52];for(int c=0;c<52;++c)d[c]=c;
  for(int j=0;j<5;++j){std::uniform_int_distribution<int> pick(j,51);std::swap(d[j],d[pick(rng)]);}
  int64_t out[169];int rc=board_net(d,cid,L,out);if(rc)return rc;
  for(int c=0;c<169;++c){i128 v=out[c];s[c]+=v;ss[c]+=u128(v*v);}
 }
 for(int c=0;c<169;++c){u128 u=u128(s[c]);sums[2*c]=uint64_t(u);sums[2*c+1]=uint64_t(u>>64);
  squares[2*c]=uint64_t(ss[c]);squares[2*c+1]=uint64_t(ss[c]>>64);}
 return 0;
}
