#include <stdio.h>
#include <stdlib.h>
int n; long fix[16][16]; long D[16][16], W[16][16]; int forb[16][16];
int p[16], used[16], best[16]; long bestc=-1; int nbest=0;
void dfs(int i,long c){
  if(bestc>=0 && c>bestc) return;
  if(i==n){ if(bestc<0||c<bestc){bestc=c;nbest=1;for(int k=0;k<n;k++)best[k]=p[k];} else if(c==bestc) nbest++; return;}
  for(int s=0;s<n;s++){ if(used[s]||forb[i][s])continue;
    long cc=c+fix[i][s]; for(int j=0;j<i;j++) cc+=W[i][j]*D[s][p[j]];
    used[s]=1;p[i]=s;dfs(i+1,cc);used[s]=0;}
}
int main(){ scanf("%d",&n);
 for(int i=0;i<n;i++)for(int j=0;j<n;j++){scanf("%d",&forb[i][j]);}
 for(int i=0;i<n;i++)for(int j=0;j<n;j++)scanf("%ld",&fix[i][j]);
 for(int i=0;i<n;i++)for(int j=0;j<n;j++)scanf("%ld",&W[i][j]);
 for(int i=0;i<n;i++)for(int j=0;j<n;j++)scanf("%ld",&D[i][j]);
 dfs(0,0); printf("%ld %d\n",bestc,nbest); for(int k=0;k<n;k++)printf("%d ",best[k]); printf("\n");}
