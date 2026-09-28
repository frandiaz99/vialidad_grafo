C ษออออออออออออออออออป                                                                              
C บ rctnglr          บ
c บ ฃltima revisiขn: บ
C บ 910331 - 23:30   บ
c ศออออออออออออออออออผ
C                                                                               
C                                                                               
C   calculo de caคos rectangulares
C
C                                                                               
	subroutine rctnglr1 (datprb,v,prsn,secc)
C
       INTEGER ERROR, datprb
	CHARACTER RESP*1
       external frect1,frect2
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /base/B
       COMMON /tirante/H
       DATA ESTRLL /'*'/
c
	prsn = ' '
	erx  = 0.00001
	erf  = 0.00001
C                                                                               
C ---------------- SI ES RECTANGULAR ---------------------------
C                                                                               
340    WRITE(*,5200)                                                          
       READ (datprb,*,err=340) B,PEND,H
       PEND=PEND/1000.                                                          
       IF(B.EQ.0.AND.PEND*H.gt.0) GO TO 365
       IF(PEND.EQ.0.AND.B*H.gt.0) GO TO 380
       IF(H.EQ.0.AND.PEND*B.gt.0) GO TO 400
       WRITE(*,5240)                                                          
       GO TO 340                                                                
C                                                                               
C ----------- DADOS EL TIRANTE Y LA PENDIENTE SE CALCULA LA BASE
C                                                                               
365    CONTinue
	rctstp = 1.0
	cotasup = 100.0
       XD=(2.**(2./3)*CMANNG*Q/PEND**0.5/H)**(3./5)                             
	call intrvl(frect2,xu,xd,rctstp,cotasup)
       B=DCTMC(FRECT2,XU,XD,erx,erf,msg,x1,x2,y)
	write(*,6000) y
	write(*,6001) x1,x2
       ERROR=365
       IF(MSG.EQ.0) WRITE(*,6020) ERROR
       IF(MSG.GT.0) GO TO 440
C                                                                               
C -------------------------- DADOS EL TIRANTE Y LA BASE SE CALCULA LA PENDIENTE 
C                                                                               
380    WRITE(*,5455)
       READ (datprb,5420) RESP
       IF(RESP.EQ.'S'.OR.RESP.EQ.'s') GO TO 390
       IF(RESP.ne.'N'.and.RESP.ne.'n') GO TO 380
       PEND=Q**2*CMANNG**2*(B+2.*H)**(4./3)/(B*H)**(10./3)                      
       GO TO 440                                                                
C                                                                               
C -------------------------- RECTANGULAR A PRESION -----------------------      
C                                                                               
390    PEND=Q**2*CMANNG**2*(2.*B+2.*H)**(4./3)/(B*H)**(10./3)                   
       PRSN=ESTRLL                                                              
       GO TO 440                                                                
C                                                                               
C -------------------------- DADOS LA PENDIENTE Y LA BASE SE CALCULA EL TIRANTE 
C                                                                               
400    CONTinue
	rctstp = 1.0
	cotasup = 100.0
       XD=(Q*CMANNG/B/PEND**0.5)**(3./5)                                        
	call intrvl(frect1,xu,xd,rctstp,cotasup)
       H=DCTMC(FRECT1,XU,XD,erx,erf,msg,x1,x2,y)
	write(*,6000) y
	write(*,6001) x1,x2
       ERROR=420                                                                
       IF(MSG.EQ.0) WRITE(*,6020) ERROR                                       
440    V=1/CMANNG*(B*H/(B+2.*H))**(2./3)*PEND**0.5                              
	secc = b*h
	return
C
C	formatos
C
5200   FORMAT(' LEE B,PEND(%.),H  ')
5240   FORMAT(' DOS VARIABLES NO PUEDEN SER CERO SIMULTANEAMENTE')
5420   FORMAT(A1)
5455   FORMAT(' CALCULA CONDUCTO A PRESION ?   (S)')
6000   format(/,t5,'fin iteracion ----- diferencia de ordenada (Q) = '
     &         ,f8.6)
6001   format(  t5,'extremos abscisas   x1= ',f8.6,2x,'x2= ',f8.6,/)
6020   FORMAT(' NO ACOTO DCTMC. ERROR LABEL',I4)
       END                                                                      
