C
C ษออออออออออออออออออป                                                                              
C บ phi_v_h          บ
c บ ฃltima revisiขn: บ
C บ 910331 - 23:30   บ
c ศออออออออออออออออออผ
C                                                                               
C                                                                               
C   Calculo de phi, v, h
C
C                                                                               
 	subroutine phi_v_h(phi,v,h)
       INTEGER ERROR
       external fcirc
       COMMON /CIRC/Q,CMANNG,PEND,D
C                                                                               
C ----------------------      CALCULA PHI      --------------------
C                                                                               
	pi	= 3.14159
	erx     = 0.00001
	erf     = 0.00001
	crcstp  = 0.1
	cotasup = 2*pi
       XD=phi
	call intrvl(fcirc,xu,xd,crcstp,cotasup)
       PHI=DCTMC(FCIRC,XU,XD,erx,erf,msg,x1,x2,y)
	write(*,6000) y
	write(*,6001) x1,x2
       ERROR=450                                                                
       IF(MSG.EQ.0) WRITE(*,6020) ERROR                                       
       V=PEND**0.5/CMANNG*((PI/4-1./8*(PHI-SIN(PHI)))/
     # (PI-PHI/2)*D)**(2./3)                                                    
       H=1./2*(1+COS(PHI/2))*D                                                  
	return
C
C	formatos
C
6000   format(/,t5,'fin iteracion ----- diferencia ordenada (Q) = '
     &         ,f8.6)
6001   format(  t5,'extremos abscisas   x1= ',f8.6,2x,'x2= ',f8.6,/)
6020   FORMAT(' NO ACOTO DCTMC. ERROR LABEL',I4)
       END                                                                      
