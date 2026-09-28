C
C  fecha original 16/2/83
C …ÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕª
C ∫ 10 MAR 94                                                          ∫
C ∫                                                                    ∫
C ∫                                                                    ∫
C »ÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕº
C
C …ÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕª                                                                              
C ∫ rcnl12           ∫    DIFERENCIA CON RCNL5 :
C ∫ £ltima revisi¢n: ∫    Se agregaron controles como el recalculo de Q
C ∫ 910403 -  9:00   ∫    y la exhibicion de los errores de corte en
c »ÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕÕº    las iteraciones.
C                                                                               
C  (MODELO DE ESCORRENTIA)
C
	integer canio
       INTEGER T0(6),DATOS,DLLV,T,T1,T2,POINT1,POINT2,TR,TD
       INTEGER ERROR, printer, datprb,point3,data
       REAL INTNSD(2,300),LNGTD,NO,m
	CHARACTER f*80 (5), modo*8
	CHARACTER TIPO*1,RESP*1,ANSWR*1, ARCHI*40
       DIMENSION A0(6),C0(6),AC(240),MTC(450,4),AUX(240)
       COMMON /CIRC/Q,CMANNG,PEND,D
      COMMON /DMINI/ DMIN
       COMMON /base/B
       COMMON /tirante/H
       COMMON /talud/m
       DATA CIRC/'C'/,RECT/'R'/,SI/'SI'/,NO/'NO'/                               
       DATA ESTRLL /'*'/,BLANCO /' '/,PRSN /' '/                                
C
C......Lee el archivo con el nombre de los archivos usados.............
C
      WRITE (*,'(A)') ' NOMBRE DEL ARCHIVO DE DATOS ?'
      READ (*,'(A)') ARCHI
      OPEN (10,FILE=ARCHI)
	read(10,'(a80)') f
	close(10)
	write(*,'(a80)') f
98767 WRITE (*,'(A)') ' DESEA EMPLEAR UN DIAMETRO MINIMO ?'
      READ (*,'(A)') RESP
      IF (RESP.EQ.'S' .OR. RESP.EQ.'s') GO TO 98765
      IF (RESP.EQ.'N' .OR. RESP.EQ.'n') GO TO 98766
      GO TO 98767
98765 WRITE (*,'(A)') ' INGRESE EL VALOR DEL DIAMETRO MINIMO'
      READ (*,*) DMIN
98766 CONTINUE

      IYUB = 1
98768 WRITE (*,99771) IYUB
      READ (*,'(A)') RESP
      IF (RESP.EQ.'S' .OR. RESP.EQ.'s') GO TO 98769
      IF (RESP.EQ.'N' .OR. RESP.EQ.'n' .OR. RESP.EQ.' ') GO TO 98770
      GO TO 98768
98769 IYUB = 2
98770 CONTINUE

C
C......Archivos usados por el programa.................................
C
      NTPRC=4
       DATOS=50                                                                 
       IMP=51                                                                   
       INT=52                                                                   
       CANIO=53                                                                  
       MCNXNS=54                                                                
C                                                                               
C ---------------------- LEE LIMITES DE LECTURA DE LOS ARCHIVOS Y --------      
C ---------------------- EL NODO DESDE EL CUAL DEBE PROCESAR -------------      
C                                                                               
7      WRITE(*,5000)
       READ (*,*,err=7) LIM1,NNDS,DLLV,NODO
C
      LRECAN=DLLV*8+20
C
	OPEN (DATOS,FILE=f(1),ACCESS='DIRECT',form='formatted',RECL=93)
        OPEN (IMP,FILE=f(2),ACCESS='DIRECT',form='formatted',RECL=128)
        OPEN (INT,FILE = f(3))
      OPEN(CANIO,FILE=f(4),access='DIRECT',form='formatted',recl=LRECAN)
	OPEN (MCNXNS,FILE= f(5))
C
	datprb = 0
5	continue
       ERX=0.00001
       ERF=0.00001                                                              
       PI=3.14159265
       CMANNG = 0.0
C                                                                               
C ---------------------- LEE LA MATRIZ DE CONEXIONES, POSICIONA ----------
C ---------------------- EL INDICE Y LOS POINTERS SEGUN EL NODO LEIDO ----      
C                                                                               
       INND=0                                                                   
       DO 10 I=1,NNDS                                                           
          READ(MCNXNS,5040) (MTC(I,J),J=1,NTPRC)                                
          IF(MTC(I,1).EQ.NODO) INND=I
10     CONTINUE                                                                 
       IF (INND.EQ.0) GO TO 1000                                                
       POINT1=INND                                                              
       POINT2=INND                                                              
	point3=1
       INDC=INND                                                                
       INND=INND-1                                                              
       IF(INND.EQ.0) GO TO 40                                                   
C                                                                               
C ---------------------- SI EL NODO NO ES EL PRIMERO , UBICA EL ----------      
C ---------------------- REGISTRO CORRESPONDIENTE EN CANIO -------------
C                                                                               
       ERROR=20                                                                 
       DO 20 J=1,INDC                                                           
          READ (CANIO,5110,END=40,ERR=1020) NV
          IF(NV.EQ.MTC(INND,1)) GO TO 40                                        
20     CONTINUE                                                                 
       WRITE(*,5030)                                                          
       STOP                                                                     
40     LIMUNO=LIM1                                                              
C                                                                               
C ---------------------- LEE EL VECTOR DE INTENSIDADES DE LLUVIA ---------      
C                                                                               
       DO 60 I=1,DLLV                                                           
          READ(INT,5080,END=8000) INTNSD(1,I), INTNSD(2,I)
60     CONTINUE                                                                 
80     INND=INND+1
	POINT1=INND
	POINT2=INND
       IF(INND.GT.NNDS) STOP                                                    
       LIM1=LIMUNO                                                              
C                                                                               
C ---------------------- LEE EL ARCHIVO DE DATOS Y FIJA VALORES INICIALES       
C                                                                               
       READ (DATOS,5100,REC=POINT1) LNGTD,(T0(I),A0(I),C0(I),I=1,LIM1)
       SDIF=0.                                                                  
       IF(T0(1).EQ.1) GO TO 90                                                  
       J=LIM1                                                                   
       DO 85 I=1,LIM1                                                           
          T0(J+1)=T0(J)                                                         
          A0(J+1)=A0(J)                                                         
          C0(J+1)=C0(J)                                                         
          J=J-1                                                                 
85     CONTINUE                                                                 
       T0(1)=1                                                                  
       A0(1)=0.                                                                 
       C0(1)=0.                                                                 
       LIM1=LIM1+1                                                              
90     LIM2=0                                                                   
       QMX=0.                                                                   
       DO 100 I=1,LIM1                                                          
          IF(T0(I).EQ.0) GO TO 110                                              
          LIM2=LIM2+1                                                           
100    CONTINUE                                                                 
C                                                                               
C ---------------------- CALCULO DE AC NODOS Y ELECCION QMX PARA ---------      
C ---------------------- DIMENSIONAR SUMIDEROS ---------------------------      
C                                                                               
110    L=LIM2-1                                                                 
       DO 120 K=1,L                                                             
          T1=T0(K)                                                              
          A1=A0(K)                                                              
          A2=A0(K+1)                                                            
          T2=T0(K+1)                                                            
          C=C0(K+1)                                                             
          DO 120 T=T1,T2                                                        
              AC(T)=((A2-A1)/(T2-T1)*(T-T1)+A1)*C                               
              Q=AC(T)*INTNSD(IYUB,T)
              IF(Q.GT.QMX) QMX=Q                                                
              IF(T.GE.DLLV) GO TO 160                                           
120    CONTINUE                                                                 
C
C -------------------------- TERMINA DE LLENAR ARREGLO AC ----------------      
C                                                                               
       LIMT=T2+1                                                                
       DO 140 T=LIMT,DLLV                                                       
          AC(T)=AC(T2)                                                          
140    CONTINUE                                                                 
C
C--------------------------- AVERIGUA SI TIENE PRECEDENTES ---------------      
C                                                                               
160    NPRC=1                                                                   
170    NPRC=NPRC+1                                                              
       IF(NPRC.LE.NTPRC.AND.MTC(INND,NPRC).NE.0) GO TO 170                      
       NPRC=NPRC-2                                                              
C                                                                               
C--------------------------- LIMPIA AUX. ---------------------------------      
C                                                                               
       DO 200 I=1,240
          AUX(I)=0.                                                             
200    CONTINUE                                                                 
       QTM=0.                                                                   
       IF(NPRC.EQ.0) GO TO 260                                                  
C                                                                               
C--------------------------- RECUPERACION ELEMENTO DE PILA  --------------      
C                                                                               
       DIF=0.                                                                   
       K=0                                                                      
220    K=K+1                                                                    
       if (K. le. NPRC) then
    	point3 = MTC(INND,K+1) - MTC(1,1) + 1
       ERROR=220
       READ (CANIO,5110,ERR=1020,REC=point3)
     #                          NV,TR,DIFER,QCANIO,(AUX(I),I=1,DLLV)
       IF(QCANIO.LE.QTM) GO TO 230
       DIF=DIFER
       QTM=QCANIO
C
C--------------------------- SUMA DE LOS AC + AUX DESPLAZADOS DENTRO DE AC      
C                                                                               
230    TD=TR+1
       DO 240 I=TD,DLLV
          AC(I)=AC(I)+AUX(I-TR)
240    CONTINUE
       GO TO 220
       endif
       SDIF=SDIF+DIF
C                                                                               
C--------------------------- BUSQUEDA DEL QTMX PARA EL CANO --------------      
C                                                                               
 260    QTMX=0.
       DO 280  T=1,DLLV                                                         
          Q=AC(T)*INTNSD(IYUB,T)/360.
          IF(Q.LE.QTMX) GO TO 280                                               
              QTMX=Q                                                            
              MIX=T                                                             
280    CONTINUE                                                                 
       IF(QTMX.LT.QTM) QTMX=QTM                                                 
C                                                                               
C-------------------  AHORA TIENE EN QMX EL Q PARA DIMENSIONAR SUMIDERO         
C                     Y EN QTMX EL Q PARA DIMENSIONAR EL CANO -----------       
C                                                                               
300    WRITE(*,5115) QTMX,MIX                                                 
       WRITE(*,5120)                                                          
       READ(datprb,5140,err=300) ltipo, lnc
	if(ltipo.eq.' '.and.
     &     (tipo.eq.'C'.or.tipo.eq.'R'.or.tipo.eq.'T')) goto 305
	tipo = ltipo
	if(tipo.eq.'c') tipo = 'C'
	if(tipo.eq.'r') tipo = 'R'
	if(tipo.eq.'t') tipo = 'T'
	if (tipo.ne.'C'.and.tipo.ne.'R'.and.tipo.ne.'T') then
		write(*,5180)
		go to 300
 	endif
        nc = lnc
305    IF(NC.GT.0) GO TO 310
	if (tipo.eq.'T')  then
		nc = 1
	else
                WRITE (*,5160)
                GO TO 300
	endif
310	WRITE(*,5125)
	READ(*,5130,err=310)COEF
	IF(COEF.NE.0.0) CMANNG = COEF
	IF(CMANNG.le.0.0) then
		write(*,5250)
		goto 310
	endif
320    Q=QTMX/NC                                                                
       IF(TIPO.EQ.'R') call rctnglr (datprb,v,prsn,secc)
       IF(TIPO.EQ.'C') call crclr (datprb,qtmx,phi,v,h,prsn,secc)
       IF(TIPO.EQ.'T') call trpcl (datprb,v,secc)
c
c________________________________________________________________________
C                                                                        |
C -------------------------- EXHIBE RESULTADOS Y PIDE ACEPTACION --------|
C________________________________________________________________________|
c
        caudal = v * secc
       WRITE(*,5320) MTC(INND,1)
	if(prsn.eq.'*') write (*,5325)
       IF(TIPO.EQ.RECT) GO TO 590
       IF(TIPO.EQ.'T') GO TO 595
       WRITE(*,5330) PHI,NC
       WRITE(*,5340) D,H
       GO TO 600                                                                
590 	WRITE(*,5350)NC
       GO TO 598
595 	WRITE(*,5355) m,NC
598     WRITE(*,5360) B,H
600    WRITE(*,5380) caudal,V
	WRITE (*,5390) CMANNG, PEND
	WRITE (*, 5395)
       WRITE(*,5400)
620    READ (datprb,5420) ANSWR
       IF(ANSWR.EQ.'S'.OR.ANSWR.EQ.'s') GO TO 640
       IF(ANSWR.EQ.'N'.OR.ANSWR.EQ.'n') GO TO 680
       WRITE(*,5440)                                                          
       GO TO 620                                                                
C                                                                               
C -------------------------- CALCULA EL TIEMPO DE RETARDO Y GRABA LA CANIO       
C                                                                               
640    TRR=(LNGTD/V+SDIF)/60                                                    
       TR=TRR+0.5                                                               
       DIF=(TRR-TR)*60                                                          
       NODO=MTC(INND,1)                                                         
       NV=MTC(INND,1)                                                           
       ERROR=640                                                                
	WRITE (CANIO,5110,ERR = 1020, REC=INND)
     *                             NV,TR,DIF,QTMX,(AC(I),I=1,DLLV)
C                                                                               
C -------------------------- GRABA EL ARCHIVO PARA IMPRESION -------------      
C                                                                               
       IF(TIPO.EQ.RECT.or.tipo.eq.'T') GO TO 660
       HH=0.                                                                    
       Z=D                                                                      
       GO TO 670                                                                
660    WRITE(*,5460)                                                          
       READ (*,*,err=660) HH
       Z=B                                                                      
670    QMX=QMX/0.36                                                             
       WRITE(IMP,5450,REC=POINT2) QTMX,MIX,LNGTD,PEND,CMANNG,PRSN,TIPO,
     # NC,Z,HH,V,H,QMX,phi,m
	m = 0
	phi = 0
       PRSN=BLANCO                                                              

99768 WRITE (*,99771) IYUB
99771 FORMAT (/' LA ECUACION DE LLUVIAS ES LA ',I1,'. DESEA CAMBIARLA?')
      READ (*,'(A)') RESP
      IF (RESP.EQ.'S' .OR. RESP.EQ.'s') GO TO 99769
      IF (RESP.EQ.'N' .OR. RESP.EQ.'n' .or. resp.eq.' ') GO TO 99770
      GO TO 99768
99769 if (iyub .eq. 1) THEN
           IYUB = 2
      ELSE
           IYUB = 1
      ENDIF
99770 CONTINUE

675    WRITE(*,5470)
       READ(datprb,5420) RESP
	if(resp.eq.'S'.or.resp.eq.'s'.or.resp.eq.' ') goto 80
       IF(RESP.EQ.'N'.OR.RESP.EQ.'n') STOP
       GO TO 675
C                                                                               
C -------------------------- SI LOS RESULTADOS FUERON RECHAZADOS , LEE EL       
C -------------------------- NODO AL QUE SE RETROCEDE -------------------       
C                                                                               
680     WRITE(*,5470)
        READ(*,5420) RESP
       IF(RESP.EQ.'N'.OR.RESP.EQ.'n') STOP
	prsn = blanco
690    WRITE(*,5540)
       READ (*,*,err=690) NODO
C                                                                               
C -------------------------- ES EL PRECEDENTE ? ------------------------------- 
C                                                                               
       IF(MTC(INND,1).EQ.NODO) GO TO 300                                        
       IF(MTC(INND,1).GT.NODO) GO TO 720                                        
       WRITE(*,5580) NODO                                                     
       GO TO 690                                                                
C                                                                               
C -------------------------- ESTA EN LA MATRIZ DE CONEXIONES ? -----------------
C                                                                               
720    IND=INND-1                                                               
       DO 740 I=1,IND                                                           
          J=INND-I                                                              
          IF(MTC(J,1).EQ.NODO) GO TO 760                                        
740    CONTINUE                                                                 
       WRITE(*,5600) NODO                                                     
       GO TO 690                                                                
C                                                                               
C -------------------------- SE ASEGURA NO HAYA ERROR DE TIPEO -----------------
C                                                                               
760    write (*,5640)
       READ (*,5420) ANSWR                                                    
       IF(ANSWR.EQ.'S'.OR.ANSWR.EQ.'s') GO TO 800
       GO TO 690                                                                
C                                                                               
C -------------------------- CORRIGE LOS PUNTEROS ------------------------      
C                                                                               
800    POINT2=J                                                                 
       POINT1=J                                                                 
       INND=J-1                                                                 
       GO TO 80                                                                 
C
C	errores
C
900    WRITE(*,6040) ERROR                                                      
       STOP                                                                     
1000   WRITE(*,6060) NODO                                                       
       STOP                                                                     
1020   WRITE(*,6080) ERROR                                                      
       STOP                                                                     
C
C	formatos
C
5000   FORMAT(/,30X,'LEE :',//,                                                 
     # ' MAXIMA LONGITUD DEL VECTOR DE SUPERFICIES      (MAX = 5)',/,
     # ' NUMERO DE NODOS',32X,'(MAX = 450)',/,
     # ' DURACION DE LA LLUVIA',26X,'(MAX = 240)',/,
     # ' NUMERO DE NODO DESDE EL CUAL SE PROCESA')
5030   FORMAT(' ERROR EN CANIO')
5040   FORMAT(10I4)                                                             
5080   FORMAT(2F10.2)
5100   FORMAT(F8.2,I3,2F7.2,I3,2F7.2,I3,2F7.2,I3,2F7.2,I3,2F7.2)
5110   FORMAT(2I3,F6.2,F8.2,240F8.2)
5115   FORMAT(' Qmax =',F10.2,10X,'T(qmax) =',I5)
5120   FORMAT(' Tipo de conducto (C, R o T) y cantidad (N¯) ')
5125	FORMAT('  Ingrese coeficiente de Manning: ',\)
5130   FORMAT (F7.4)
5140   FORMAT(A1,1X,I1)
5160   FORMAT(' EL NUMERO DE CONDUCTOS NO PUEDE SER MENOR QUE 1')
5180   FORMAT(' ESE TIPO DE CONDUCTO NO ESTA PREVISTO')
5200   FORMAT(' LEE B,PEND(%.),H  ')
5240   FORMAT(' DOS VARIABLES NO PUEDEN SER CERO SIMULTANEAMENTE')
5250   FORMAT(' EL n DE MANNING NO PUEDE SER < = CERO')
5260   FORMAT(' LEE D,PEND(%.) ')
5300   FORMAT(' PEND Y D NO PUEDEN SER CERO SIMULTANEAMENTE')
5320   FORMAT('  ',T10,'⁄ƒƒƒƒƒƒƒƒƒƒƒ RESULTADOS NODO:',I4,'ƒƒƒƒƒƒƒƒƒƒø')
5325   format('  ',T10,'≥       **** conducto a presi¢n ****       ≥')
5330   FORMAT('  ',T10,'≥ PHI =',F12.8,'         NC =',I5,'      ≥')
5340   FORMAT('  ',T10,'≥ D   =',F10.2,'            H =',F10.2,  ' ≥')
5350   FORMAT('  ',T10,'≥ rectangular               NC =',I5,'      ≥')
5355   FORMAT('  ',T10,'≥ m   =',F10.2,'           NC =',I5,'      ≥')
5360   FORMAT('  ',T10,'≥ B   =',F10.2,'            H =',F10.2,  ' ≥')
5380   FORMAT('  ',T10,'≥ Q   =',F10.2,'            V =',F10.2,  ' ≥')
5390   FORMAT('  ',T10,'≥ N   =',F10.5,'         PEND =',F10.6,  ' ≥')
5395   FORMAT('  ',T10,'¿ƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒŸ')
C                       123456789012345678901234567890123456789012345
C                                1         2         3         4
C⁄ƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒø
C≥                                             ≥
C≥                                             ≥
C¿ƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒƒŸ

5400   FORMAT(/,'           ACEPTA ESTOS RESULTADOS ?   (S / N): ',\)
5420   FORMAT(A1)
5440   FORMAT(' POR FAVOR, CONTESTE S O N')
5450   FORMAT(F7.2,I4,F8.2,F9.5,F7.4,A1,A1,I4,3F7.2,F8.2,F9.2,f9.6,f6.2)
5455   FORMAT(' CALCULA CANO A PRESION ?   (S)')
5460   FORMAT(' LEE H1')
5470   FORMAT(' DESEA CONTINUAR ?')
5540   FORMAT(' LEE NUMERO DE NODO ')
5580   FORMAT(I4,' : NODO MAL DADO')                                            
5600   FORMAT(' EL NODO ',I4,'  NO EXISTE')
5640   FORMAT(' ESTA SEGURO ?  (S / N)')
6020   FORMAT(' NO ACOTO DCTMC. ERROR LABEL',I4)
6040   FORMAT(' FIN DE ARCHIVO EN LECTURA DE CANIO, LABEL',I5)                   
6060   FORMAT(' EL NODO ',I3,'  NO EXISTE EN LA MATRIZ DE CONEXIONES')          
6080   FORMAT(' ERROR EN TRANSFERENCIA CON CANIO, LABEL',I5,//)
8000	WRITE (*,'(''ENCONTRO FIN DE ARCHIVO EN INT.'')')
	write(*,'(i3,f15.3)') I,INTNSD(1,I-1),INTNSD(2,I-1)
       END                                                                      
