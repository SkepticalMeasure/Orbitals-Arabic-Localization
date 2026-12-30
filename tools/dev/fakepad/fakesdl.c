// Test-only stand-in for SDL3's gamepad calls: two pads driven by pad.txt in the game's working folder
// ("lx ly rx ry buttons" twice; sticks -100..100, up positive; buttons = bit per SDL button index, 16/17 = ZL/ZR). FAKEPAD_ID=vid:pid (hex) picks the model.
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define X __declspec(dllexport)
typedef unsigned U;static int v[10];static DWORD last;static int pads[2]={1,2};
static void rd(void){DWORD t=GetTickCount();if(t-last<8)return;last=t;FILE*f=fopen("pad.txt","r");if(!f)return;int w[10]={0},i=0;while(i<10&&fscanf(f,"%d",&w[i])==1)i++;fclose(f);if(i==10)memcpy(v,w,sizeof v);}
static void id(U*a,U*b){*a=0x57e;*b=0x2009;char*e=getenv("FAKEPAD_ID");if(e)sscanf(e,"%x:%x",a,b);}
X _Bool SDL_Init(U f){return 1;}
X U*SDL_GetGamepads(int*n){U*r=malloc(12);r[0]=1;r[1]=2;r[2]=0;if(n)*n=2;return r;}
X U*SDL_GetJoysticks(int*n){return SDL_GetGamepads(n);}
X void SDL_free(void*p){free(p);}
X _Bool SDL_IsGamepad(U i){return 1;}
X const char*SDL_GetJoystickNameForID(U i){return "Test pad";}
X unsigned short SDL_GetJoystickVendorForID(U i){U a,b;id(&a,&b);return a;}
X unsigned short SDL_GetJoystickProductForID(U i){U a,b;id(&a,&b);return b;}
X void*SDL_OpenGamepad(U i){return i>=1&&i<=2?&pads[i-1]:0;}
X void SDL_CloseGamepad(void*g){}
X _Bool SDL_GamepadConnected(void*g){return 1;}
X _Bool SDL_GetGamepadButton(void*g,int b){rd();return b>=0&&b<16&&(v[5*((int*)g-pads)+4]>>b&1);}
X short SDL_GetGamepadAxis(void*g,int a){rd();int*q=v+5*((int*)g-pads);if(a>=4)return q[4]>>(12+a)&1?32767:0;return (a&1?-1:1)*q[a]*327;}
X void SDL_SetJoystickEventsEnabled(_Bool e){}
X void SDL_SetGamepadEventsEnabled(_Bool e){}
X void SDL_UpdateGamepads(void){}
X _Bool SDL_RumbleGamepad(void*g,unsigned short a,unsigned short b,U c){return 1;}
X _Bool SDL_GamepadHasSensor(void*g,int s){return 0;}
X _Bool SDL_SetGamepadSensorEnabled(void*g,int s,_Bool e){return 0;}
X _Bool SDL_GetGamepadSensorData(void*g,int s,float*d,int n){return 0;}
X void SDL_SetEventEnabled(U t,_Bool e){}
X int SDL_PeepEvents(void*e,int n,int a,U lo,U hi){return 0;}
