// Reuse exact rank-prefix/private-card removal; no solver source changes.
#include "public_chance_core.cc"
#include <random>

extern "C" int vector_call_board(const int*board,const int*cid,const double*L,
                                  const double*Z,const int*combos,double*out) {
 bool used[52]{};for(int i=0;i<5;++i){if(board[i]<0||board[i]>=52||used[board[i]])return -1;used[board[i]]=true;}
 struct Hand{int a,b;uint64_t rank;};std::vector<Hand> h;
 for(int a=0;a<52;++a)if(!used[a])for(int b=a+1;b<52;++b)if(!used[b]){
  int cs[7]{a,b,board[0],board[1],board[2],board[3],board[4]};h.push_back({a,b,fast(cs)});
 }
 std::stable_sort(h.begin(),h.end(),[](const Hand&a,const Hand&b){return a.rank<b.rank;});
 int holes[2162],ranks[1081],group=-1;uint64_t last=0;double reach[1081],mass[1081],win[1081];
 for(int i=0;i<1081;++i){if(!i||h[i].rank!=last)++group;last=h[i].rank;
  holes[2*i]=h[i].a;holes[2*i+1]=h[i].b;ranks[i]=group;int c=cid[h[i].a*52+h[i].b];if(c<0||c>=169)return -2;reach[i]=L[c];}
 if(pcs_terminal(1081,holes,ranks,reach,mass,win))return -3;
 std::fill(out,out+169,0.);
 for(int i=0;i<1081;++i)out[cid[h[i].a*52+h[i].b]]+=100*win[i]-50*mass[i];
 double ratio=1.;for(int j=0;j<5;++j)ratio*=double(52-j)/(48-j);
 for(int c=0;c<169;++c){if(combos[c]<1||!std::isfinite(Z[c])||Z[c]<0)return -4;
  out[c]=Z[c]>0?out[c]*ratio/(Z[c]*combos[c]):0.;}
 return 0;
}

extern "C" int vector_call(const int*cid,const double*L,const double*Z,const int*combos,
                            uint64_t n,uint64_t seed,double*mean,double*variance) {
 if(n<2)return -1;for(int c=0;c<169;++c)if(!std::isfinite(L[c])||L[c]<0)return -2;
 std::mt19937_64 rng(seed);std::fill(mean,mean+169,0.);std::fill(variance,variance+169,0.);
 for(uint64_t k=1;k<=n;++k){int deck[52],board[5];for(int c=0;c<52;++c)deck[c]=c;
  for(int j=0;j<5;++j){std::uniform_int_distribution<int> pick(j,51);int v=pick(rng);std::swap(deck[j],deck[v]);board[j]=deck[j];}
  double x[169];int rc=vector_call_board(board,cid,L,Z,combos,x);if(rc)return rc;
  for(int c=0;c<169;++c){double d=x[c]-mean[c];mean[c]+=d/k;variance[c]+=d*(x[c]-mean[c]);}
 }
 for(int c=0;c<169;++c)variance[c]/=(n-1);return 0;
}
