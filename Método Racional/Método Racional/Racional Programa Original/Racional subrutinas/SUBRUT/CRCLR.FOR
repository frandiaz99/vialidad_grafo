C
C ษออออออออออออออออออป                                                                              
C บ crclr2           บ      TOMO 0.10m COMO DIAMETRO MINIMO.
c บ ฃltima revisiขn: บ
C บ 910520 - 15:30   บ
c ศออออออออออออออออออผ
C                                                                               
C                                                                               
C   calculo de caคos circulares
C
C                                                                               
	subroutine crclr(datprb,qtmx,phi,v,h,prsn,secc)
C
       INTEGER datprb
       COMMON /CIRC/Q,CMANNG,PEND,D
      COMMON /DMINI/ DMIN
       DATA ESTRLL /'*'/
c
c **********FIJARSE SI ES NECESARIO AQUI**************
	PRSN = ' '
C ****************************************************
c	pi = 3.14159
      PI=ATAN(1.)*4.
C                                                                               
C -------------------------- SI ES CIRCULAR -----------------------------       
C                                                                               
460    WRITE(*,5260)                                                          
       READ (datprb,*,err=460) D,PEND
       PEND=PEND/1000.                                                          
       IF(PEND.gt.0.AND.D.gt.0) GO TO 470
       IF(D.gt.0.AND.PEND.EQ.0) GO TO 480
       IF(PEND.gt.0.AND.D.EQ.0) GO TO 500
       WRITE(*,5300)                                                          
       GO TO 460                                                                
C                                                                               
C -------------------------- CASO CANO EXISTENTE ------------------------       
C                                                                               
470    PHI=1.00507815                                                           
       H=0.938*D                                                                
       QC=PEND**0.5*D**(8./3)/CMANNG*(PI/4-1./8*(PHI-SIN(PHI)))**(5./3)/        
     # (PI-PHI/2)**(2./3)                                                       
c      IF(QC.GE.QTMX) then
       IF(QC.GE.Q) then
		call phi_v_h(phi,v,h)
	else
C                                                                               
C -------------------------- CALCULA CANO A PRESION ---------------------       
C                                                                               
	       PHI=0.
	       H=D
	       V=(Q/PI/D**2)*4
	       PEND=10.294*(CMANNG*Q)**2/D**5.333
	       PRSN=ESTRLL
	endif
	secc = d**2 *(pi/4. - (phi - sin(phi))/8.)
	return
C                                                                               
C -------------------------- DADO EL DIAMETRO SE CALCULA LA PENDIENTE ---       
C                                                                               
480    PEND=(Q*CMANNG/D**(8./3)/0.33528)**2                                     
       PHI=1.00507815                                                           
       H=0.938*D                                                                
       V=1/CMANNG*PEND**0.5*D**(2./3)*0.43811                                   
	secc = d**2 *(pi/4. - (phi - sin(phi))/8.)
	return
C                                                                               
C -------------------------- DADA LA PENDIENTE SE CALCULA EL DIAMETRO ----      
C                                                                               
500    D=(Q*CMANNG/PEND**0.5/0.33528)**(3./8)                                   
       PHI=1.00507815                                                           
       IF(D.lt.DMIN) then
	      D=DMIN
	else
C                                                                               
C -------------------------- FIJA DIAMETRO COMERCIAL --------------------       
C                                                                               
	      IF(AMOD(D,0.1).EQ.0) then
		        V=PEND**0.5/CMANNG*
     #		          ((PI/4-1./8*(PHI-SIN(PHI)))/
     #			  (PI-PHI/2)*D)**(2./3)
		        H=1./2*(1+COS(PHI/2))*D
                	secc = d**2 *(pi/4. - (phi - sin(phi))/8.)
			return
	       endif
	       D=D-AMOD(D,0.1) + 0.1
	endif
	call phi_v_h (phi,v,h)
	secc = d**2 *(pi/4. - (phi - sin(phi))/8.)
	return
C
C	formatos
C
5260   FORMAT(' LEE D,PEND(%.) ')
5300   FORMAT(' PEND Y D NO PUEDEN SER CERO SIMULTANEAMENTE')
       END                                                                      
