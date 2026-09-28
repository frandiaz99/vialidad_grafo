C  ษออออออออออออออออออออป
C  บ  PLRES             บ  PLANILLA DE RESULTADOS - METODO RACIONAL
C  บ  ultima revisiขn:  บ
C  บ  10 MAY 92         บ
C  ศออออออออออออออออออออผ
      DIMENSION F(5)
      REAL LNGTD,NUEVE,m
      INTEGER PAGINA,FRMLA
      CHARACTER *80 F, ARSAL, TITU1, TITU2, TITU3
      CHARACTER CNDCTO*15, CUENCA*5, TRAMO*8, BLANCO*1, CNDANT*1,
     *          PRSN*1, TIPO*1
      DATA CIRC/'C'/,RECT/'R'/,trap/'T'/,NUEVE/'9'/, BLANCO/' '/
	write (*,'(''   Nombre del archivo de salidas'')')
C
      READ (*,'(A)') ARSAL
      OPEN (10,FILE=ARSAL)
C
	read(10,'(a80)') f
	close(10)
	write(*,'(a80)') f
       FRMLA=47                                                                 
       IZQ=55                                                                   
       IMP=56                                                                   
       OPEN (3,FILE=F(5))
	write (*,'(''   Recurrencia en aคos ?'')')
      read (*,*) irrec
       OPEN (FRMLA,FILE= f(1),RECL=80)
       OPEN (IZQ,FILE= f(2),RECL=64)
       OPEN (IMP,FILE= f(3),RECL=128)
       READ(FRMLA,5180) TITU1, TITU2, TITU3
 5180 FORMAT (A80/,A80/,A80)
       READ(FRMLA,5200) PAGINA                                                  
 5200  FORMAT(I2)
20     LINEAS=0                                                                 
       PAGINA=PAGINA+1                                                          
       WRITE(3,5220) PAGINA                                                     
5220   FORMAT('1             ',T122,'PAGINA',I4,//)
       WRITE(3,5270)
5270   FORMAT(' ',T30,'DESAGUES PLUVIALES  -  METODO RACIONAL',//)
       WRITE(3,5260) TITU1, TITU2, TITU3
5260   FORMAT(3(T30,A80/))
       WRITE(3,5280)                                                            
       WRITE(3,5300)                                                            
       WRITE(3,5320)                                                            
       WRITE(3,5340)                                                            
       WRITE(3,5281)
5140   FORMAT('ULTIMA PAGINA DE LA PLANILLA ANTERIOR   (I2)')                   
5160   FORMAT('NOMBRE DE LA OBRA')                                              
5280   FORMAT(' ษ',31('อ'),'ั',36('อ'),'ั',34('อ'),'ั',14('อ'),'ั',
     *              8('อ'),'ป')
5300   FORMAT(' บ   CONDUCTO     CUENCA  TRAMO  ณ GASTO   T   ',
     # ' LONG.   PEND.  ',3X,'n',3X,'ณ',5X,' SECCION DE CONDUCTOS  ',
     # 6X,'ณTIRANTE VELOC.ณGASTO ENบ')
5320   FORMAT(' บ',T34,'ณ  MAX  QMAX ',T49,
     # 'TRAMO    ',T64,'MANNINGณ',T106,'ณ',T121,'ณSUMIDEROบ')
5340   FORMAT(' บ',T18,'   Nง   ',T34,'ณ  m3/s  min     m    ',
     # T71,'ณ TIPO  Nง    DIMENSIONES [m]      ณ   m     m/s  ณ',
     # '  l/s   บ')
5281   FORMAT(' ฬ',31('อ'),'ุ',36('อ'),'ุ',34('อ'),'ุ',14('อ'),'ุ',
     *              8('อ'),'น')
40     IF(LINEAS.GT.40) GO TO 80                                                
       READ(IZQ,5400,end=100) CNDCTO,CUENCA,TRAMO
5400   FORMAT(A15,1x,A5,1x,A8)
       IF(CNDCTO(1:1).EQ.BLANCO) GO TO 50
       WRITE(3,5420)
5420   FORMAT(' บ',31(' '),'ณ',36(' '),'ณ',34(' '),'ณ',14(' '),'ณ',
     *              8(' '),'บ')
       LINEAS=LINEAS+1                                                          
50     CNDANT=CNDCTO(1:1)
       READ(IMP,5450,END=120) QTMX,MIX,LNGTD,PEND,CMANNG,PRSN,TIPO,             
     # NC,Z,HH,V,H,QMX,phi,m
5450   FORMAT(F7.2,I4,F8.2,F9.5,F7.4,A1,A1,I4,3F7.2,F8.2,F9.2,f9.6,f6.2)

       IF(MIX.EQ.0) GO TO 120                                                   
       IF(TIPO.EQ.RECT) GO TO 60                                                
	if (tipo.eq.trap) go to 55
       WRITE(3,5455) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,              
     # CMANNG,NC,Z,H,V,QMX
5455   FORMAT(' บ ',A15,1X,A5,1X,A8,'ณ',F7.2,I4,F8.2,1X,A1,F7.5,F7.4,
     # ' ณ CIRC ',I2,'  D=',F5.2,16X,' ณ',F6.2,F6.2,'  ณ',F7.0,' บ')
       LINEAS=LINEAS+1                                                          
       GO TO 40
c
c------trap--------------------------------------------------------
c
55     WRITE(3,5470) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,
     # CMANNG,NC,HH,Z,m,H,V,QMX
5470   FORMAT(' บ ',A15,1X,A5,1X,A8,'ณ',F7.2,I4,F8.2,1X,A1,F7.5,F7.4,
     # ' ณ TRAP ',I2,'  H=',F5.2,' B=',F5.2,' m=',F5.2,' ณ',F6.2,F6.2,
     # '  ณ',F7.0,' บ')
       LINEAS=LINEAS+1
       GO TO 40                                                                 
c
c------especial---------------------------------------------------
c
60     IF(CMANNG.NE.0) GO TO 70                                                 
       WRITE(3,5458) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,              
     # NC,HH,Z,H,V,QMX
5458   FORMAT(' บ ',A15,1X,A5,1X,A8,'ณ',F7.2,I4,F8.2,1X,A1,F7.5,7X,
     # ' ณ F.P. ',I2,'  H=',F5.2,' B=',F5.2,8X,' ณ',F6.2,F6.2,'  ณ',
     # F7.0,' บ')
       LINEAS=LINEAS+1
       GO TO 40                                                                 
c
c------rect------------------------------------------------
c
70     WRITE(3,5460) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,              
     # CMANNG,NC,HH,Z,H,V,QMX                                                   
5460   FORMAT(' บ ',A15,1X,A5,1X,A8,'ณ',F7.2,I4,F8.2,1X,A1,F7.5,F7.4,
     # ' ณ RECT ',I2,'  H=',F5.2,' B=',F5.2,8x,' ณ',F6.2,F6.2,
     # '  ณ',F7.0,' บ')

	lineas = lineas + 1
       GO TO 40                                                                 
80     WRITE(3,5282)
5282   FORMAT(' ศ',31('อ'),'ฯ',36('อ'),'ฯ',34('อ'),'ฯ',14('อ'),'ฯ',
     *              8('อ'),'ผ')
       GO TO 20                                                                 
100    WRITE(3,5282)
       STOP ' SE ACABO EL ARCHIVO IZQ'
120    WRITE(3,5282)
       STOP ' SE ACABO EL ARCHIVO IMP'
       END                                                                      
