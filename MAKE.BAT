@echo off
set path=C:\BIN;Z:\
set include=C:\INC
set lib=C:\LIB
cd CLOCK
cl -c -u -G2ws -Zpe -Os CLOCK.C CLKINIT.C > cc.log
masm -DMemS=1 gettime.asm; > asm.log
masm clockdat; > dat.log
link clockdat; > dl.log
exe2bin clockdat > bin.log
rc -r clock.rc > rc.log
link clock clkinit gettime, clock/NOE/NOD/align:16/m, /map, libw commdlg snocrt shell, clock.def > link.log
rc clock.res > final.log
cd \CALC
cl -c -FPc -G2sw -W3 -AM -Oalps -Zp -NT SCICALC_MAIN scimain.c sciproc.c scidraw.c scicomm.c > cc1.log
cl -c -FPc -G2sw -W3 -AM -Oalps -Zp -NT SCICALC_MAIN scikeys.c sciset.c sciexp.c scioper.c > cc2.log
cl -c -FPc -G2sw -W3 -AM -Oalps -Zp -NT SCICALC_FUNC scidisp.c scifunc.c > cc3.log
cl -c -FPc -G2sw -W3 -AM -Oalps -Zp -NT SCICALC_MENU scimenu.c scistat.c > cc4.log
rc -r calc.rc > rc.log
link @scicalc.lnk > link.log
rc calc.res > final.log
exit
