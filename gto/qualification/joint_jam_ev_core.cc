// Joint physical private-deal conditional equity; no policy approximation.
#include "public_chance_core.cc"
#include <random>
extern "C" int joint_equity_counts(const int* hands,const double* cdf,int P,
 uint64_t n,uint64_t seed,uint64_t* out){
 if(P<1||P>15925||n<1||n>(1ULL<<25))return -1;
 std::vector<std::array<int,48>> decks(P);
 double prev=0.;
 for(int i=0;i<P;++i){
  bool used[52]{};
  for(int j=0;j<4;++j){int c=hands[4*i+j];if(c<0||c>=52||used[c])return -2;used[c]=true;}
  if(!std::isfinite(cdf[i])||cdf[i]<prev||cdf[i]>1.)return -3;prev=cdf[i];
  int k=0;for(int c=0;c<52;++c)if(!used[c])decks[i][k++]=c;
 }
 if(prev!=1.)return -4;
 std::mt19937_64 rng(seed);
 std::uniform_int_distribution<int> pick(0,47);
 uint64_t wins=0,ties=0;
 for(uint64_t i=0;i<n;++i){
  double u=(rng()>>11)*0x1.0p-53;
  int p=std::upper_bound(cdf,cdf+P,u)-cdf;
  int a[7]{hands[4*p],hands[4*p+1]},b[7]{hands[4*p+2],hands[4*p+3]},selected[5]{};
  for(int j=0;j<5;++j){int x;bool duplicate;do{x=pick(rng);duplicate=false;for(int k=0;k<j;++k)if(selected[k]==x)duplicate=true;}while(duplicate);
   selected[j]=x;a[j+2]=b[j+2]=decks[p][x];}
  auto x=fast(a),y=fast(b);wins+=x>y;ties+=x==y;
 }
 out[0]=wins;out[1]=ties;return 0;
}
