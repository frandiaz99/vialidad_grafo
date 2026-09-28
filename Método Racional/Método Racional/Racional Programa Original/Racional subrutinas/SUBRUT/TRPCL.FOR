C ษออออออออออออออออออป                                                                              
C บ trpcl            บ
c บ ฃltima revisiขn: บ
C บ 910331 - 23:30   บ
c ศออออออออออออออออออผ
C                                                                               
C                                                                               
C   calculo de conductos trapeciales
C
C                                                                               
	subroutine trpcl (datprb,v,secc)
C
       INTEGER ERROR, datprb
	real m
	CHARACTER RESP*1
       external ftrap1,ftrap2,ftrap3
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /base/B
       COMMON /tirante/H
       COMMON /talud/m
c
	erx  = 0.00001
	erf  = 0.00001
C                                                                               
C ----------------------- SI ES TRAPECIAL ---------------------
C                        se leen los datos
C                                                                               
340    WRITE(*,5200)                                                          
       READ (datprb,*,err=350) B,PEND,H,m
       PEND=PEND/1000.                                                          
       IF(B.EQ.0.AND.PEND.gt.0.and.h.gt.0.and.m.gt.0) GO TO 365
       IF(PEND.EQ.0.AND.B.gt.0.and.h.gt.0.and.m.gt.0) GO TO 380
       IF(H.EQ.0.AND.PEND.gt.0.and.b.gt.0.and.m.gt.0) GO TO 400
       IF(m.EQ.0.AND.PEND.gt.0.and.b.gt.0.and.h.gt.0) GO TO 420
       WRITE(*,5240)                                                          
       GO TO 340                                                                
C
C	Datos no validos
C
350    WRITE(*,5250)
       GO TO 340                                                                
C                                                                               
C ----------- DADOS EL TIRANTE, LA PENDIENTE, y m SE CALCULA LA BASE
C                                                                               
365    CONTinue
	rctstp = 1.0
	cotasup = 100.0
       XD=((2.*sqrt(1+m**2))**(2./3)*CMANNG*Q/PEND**0.5/H)**(3./5)-
     #    m*H
	call intrvl(ftrap2,xu,xd,rctstp,cotasup)
       B=DCTMC(Ftrap2,XU,XD,erx,erf,msg,x1,x2,y)
	write(*,6000) y
	write(*,6001) x1,x2
       IF(MSG.GT.0) GO TO 440
       ERROR=365
       WRITE(*,6020) ERROR
       STOP
C                                                                               
C ----------- DADOS EL TIRANTE, LA BASE y m SE CALCULA LA PENDIENTE
C                                                                               
380    continue
       PEND=Q**2*CMANNG**2*(B+2.*H*sqrt(1+m**2))**(4./3)/
     #      (B*H+m*h**2)**(10./3)
       GO TO 440                                                                
C                                                                               
C ----------- DADOS LA PENDIENTE, LA BASE y m SE CALCULA EL TIRANTE
C                                                                               
400    CONTinue
	rctstp = 1.0
	cotasup = 100.0
C
C ++++ AQUI PODRIA HABER ALGUNA EVALUACION
C
C       XD=(Q*CMANNG/B/PEND**0.5)**(3./5)
	xd = 0.0
	call intrvl(ftrap1,xu,xd,rctstp,cotasup)
       H=DCTMC(Ftrap1,XU,XD,erx,erf,msg,x1,x2,y)
	write(*,6000) y
	write(*,6001) x1,x2
       IF(MSG.GT.0) GO TO 440
       ERROR=400
       WRITE(*,6020) ERROR
       STOP
C                                                                               
C ----------- DADOS LA PENDIENTE, LA BASE y EL TIRANTE SE CALCULA m   
C                                                                               
420    CONTinue
	rctstp = 0.1
	cotasup = 10.0
       XD=((b+2*h)**(2./3)*CMANNG*Q/PEND**0.5/H**(10./3))**(3./5)-
     #    b/H
	call intrvl(ftrap3,xu,xd,rctstp,cotasup)
       m=DCTMC(Ftrap3,XU,XD,erx,erf,msg,x1,x2,y)
	write(*,6000) y
	write(*,6001) x1,x2
       IF(MSG.GT.0) GO TO 440
       ERROR=420                                                                
       WRITE(*,6020) ERROR
       STOP
C
C ----------- SE CALCULA LA VELOCIDAD
C
440    V=1/CMANNG*((B*H+m*h**2)/(B+2.*H*sqrt(1+m**2)))**(2./3)*
     #   PEND**0.5
	secc = b*h + m*h**2
	return
C
C	formatos
C
5200   FORMAT(' LEE B,PEND(%.),H,m  ')
5240   FORMAT(' Uno de los datos debe ser 0 y los otros > 0  ')
5250   FORMAT(' Los datos no son validos. Vuelva a ingresarlos. ')
6000   format(/,t5,'fin iteracion ----- diferencia ordenada (Q) = '
     &         ,f8.6)
6001   format(  t5,'extremos abscisas   x1= ',f8.6,2x,'x2= ',f8.6,/)
6020   FORMAT(' NO ACOTO DCTMC. ERROR LABEL',I4)
       END                                                                      
