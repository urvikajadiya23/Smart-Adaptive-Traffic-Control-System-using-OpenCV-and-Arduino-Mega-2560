#include <Arduino.h>
#include <stdlib.h>
const byte R[]={2,22,7,27}, Y[]={3,23,8,28}, G[]={4,24,9,29};
const byte L[]={5,25,10,30}, T[]={6,26,11,31};
const byte PR[]={32,36,34,38}, PG[]={33,37,35,39};
const byte IR[]={A1,A2,A3,A4}, LDR=A0;
const int DARK=400, BEAM=300; // calibrate on your hardware
const unsigned long GREEN_MIN=5000, GREEN_MAX=20000, DEFAULT_MS=8000;
const unsigned long YELLOW_MS=3000, CLEAR_MS=2000, PER_CAR=2500;
const unsigned long DEBOUNCE=300, CAMERA_TIMEOUT=10000;
int camera[4]={0,0,0,0};
unsigned int crossings[4]={0,0,0,0};
bool blocked[4]={false,false,false,false};
unsigned long lastHit[4]={0,0,0,0};
bool night=false, haveCamera=false;
unsigned long lastCamera=0, lastLight=0;
char line[48]; byte len=0; bool overflow=false;
enum Phase {GREEN,YELLOW,CLEAR};
Phase phase=CLEAR;
byte lane=0;
unsigned long started=0, duration=CLEAR_MS;

void readCounts(){
  while(Serial.available()){
    char c=Serial.read();
    if(c=='\n'){
      if(!overflow){
        line[len]=0; int n,e,s,w; char extra;
        if(sscanf(line,"%d,%d,%d,%d %c",&n,&e,&s,&w,&extra)==4 &&
           n>=0 && e>=0 && s>=0 && w>=0 && n<=999 && e<=999 && s<=999 && w<=999){
          camera[0]=n; camera[1]=e; camera[2]=s; camera[3]=w;
          lastCamera=millis(); haveCamera=true;
        }
      }
      len=0; overflow=false;
    } else if(c!='\r' && !overflow){
      if(len<sizeof(line)-1) line[len++]=c; else overflow=true;
    }
  }
}
void updateMode(){
  unsigned long now=millis();
  if(now-lastLight<100) return;
  lastLight=now;
  bool next=analogRead(LDR)<DARK;
  if(next!=night){
    night=next;
    for(byte i=0;i<4;i++){
      crossings[i]=0; blocked[i]=analogRead(IR[i])<BEAM;
    }
    Serial.println(night?"MODE NIGHT":"MODE DAY");
  }
}
void pollBeams(){
  unsigned long now=millis();
  for(byte i=0;i<4;i++){
    bool b=analogRead(IR[i])<BEAM;
    if(b && !blocked[i] && now-lastHit[i]>=DEBOUNCE){
      if(crossings[i]<999) crossings[i]++;
      lastHit[i]=now;
    }
    blocked[i]=b;
  }
}
unsigned long greenTime(unsigned int n){
  if(n>=8) return GREEN_MAX;
  return constrain((unsigned long)n*PER_CAR,GREEN_MIN,GREEN_MAX);
}
void allRed(){
  for(byte i=0;i<4;i++){
    digitalWrite(G[i],LOW); digitalWrite(Y[i],LOW);
    digitalWrite(L[i],LOW); digitalWrite(T[i],LOW);
    digitalWrite(PG[i],LOW); digitalWrite(R[i],HIGH); digitalWrite(PR[i],HIGH);
  }
}
void startGreen(){
  allRed();
  unsigned long d=DEFAULT_MS;
  if(night){ d=greenTime(crossings[lane]); crossings[lane]=0; }
  else if(haveCamera && millis()-lastCamera<=CAMERA_TIMEOUT) d=greenTime(camera[lane]);
  digitalWrite(R[lane],LOW); digitalWrite(G[lane],HIGH);
  // Turn and pedestrian outputs intentionally remain red/off: enable only
  // after verifying the model's crossing geometry and conflicting movements.
  phase=GREEN; duration=d; started=millis();
  Serial.print("PHASE "); Serial.print(lane); Serial.print(" GREEN_MS "); Serial.println(d);
}
void startYellow(){
  allRed(); digitalWrite(R[lane],LOW); digitalWrite(Y[lane],HIGH);
  phase=YELLOW; duration=YELLOW_MS; started=millis();
}
void setup(){
  Serial.begin(9600);
  for(byte i=0;i<4;i++){
    pinMode(R[i],OUTPUT); pinMode(Y[i],OUTPUT); pinMode(G[i],OUTPUT);
    pinMode(L[i],OUTPUT); pinMode(T[i],OUTPUT); pinMode(PR[i],OUTPUT); pinMode(PG[i],OUTPUT);
  }
  allRed(); started=millis();
  night=analogRead(LDR)<DARK;
  Serial.println(night?"MODE NIGHT":"MODE DAY");
}
void loop(){
  readCounts(); updateMode(); if(night) pollBeams();
  if(millis()-started>=duration){
    if(phase==GREEN) startYellow();
    else if(phase==YELLOW){ allRed(); phase=CLEAR; duration=CLEAR_MS; started=millis(); }
    else { if(started!=0 || lane!=0) { /* initial clearance handled below */ }
      static bool first=true;
      if(!first) lane=(lane+1)%4;
      first=false; startGreen();
    }
  }
}
