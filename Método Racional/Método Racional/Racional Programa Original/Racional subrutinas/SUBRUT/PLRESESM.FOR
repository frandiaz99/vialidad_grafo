C                                                                               
C  ษออออออออออออออออออออป
C  บ  ESCORR2  910318   บ     SEGUNDA PLANILLA MODELO DE ESCORRENTIA
C  บ  ultima revisiขn:  บ
C  บ  910402 - 15:30    บ
C  ศออออออออออออออออออออผ
       DIMENSION CNDCTO(15),CUENCA(5),TRAMO(8),BLANCO(131),NOMBRE(80)
       REAL LNGTD,NUEVE,m
       INTEGER PAGINA,FRMLA                                                     
	character f*80 (4), ARSAL*80
       DATA CIRC/'C'/,RECT/'R'/,trap/'T'/,NUEVE/'9'/,BLANCO/131*' '/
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
       OPEN (3,FILE='LPT1')
	write (*,'(''   Recurrencia en aคos ?'')')
      read (*,*) irrec
       OPEN (FRMLA,FILE= f(1),RECL=80)
       OPEN (IZQ,FILE= f(2),RECL=64)
       OPEN (IMP,FILE= f(3),RECL=128)
       PAGINA=0                                                                 
       READ(FRMLA,5180) NOMBRE                                                  
       READ(FRMLA,5180) FORMLA                                                  
       READ(FRMLA,5180) FORML2
       READ(FRMLA,5200) PAGINA                                                  
20     LINEAS=0                                                                 
       PAGINA=PAGINA+1                                                          
       WRITE(3,5220) PAGINA                                                     
       WRITE(3,5260) NOMBRE                                                     
       WRITE(3,5270)                                                            
       WRITE(3,5275) IRREC
5275   FORMAT(' ',T30,'RECURRENCIA = ',I3,' AฅOS',//)
       WRITE(3,5280)                                                            
       WRITE(3,5300)                                                            
       WRITE(3,5320)                                                            
       WRITE(3,5340)                                                            
       WRITE(3,5280)                                                            
40     IF(LINEAS.GT.40) GO TO 80                                                
       READ(IZQ,5400,end=100) CNDCTO,CUENCA,TRAMO
c-------------------------------IF(CNDCTO(1).EQ.NUEVE) GO TO 100
       IF(CNDCTO(1).EQ.BLANCO(1)) GO TO 50                                      
       WRITE(3,5420) BLANCO                                                     
       LINEAS=LINEAS+1                                                          
50     CNDANT=CNDCTO(1)                                                         
       READ(IMP,5450,END=120) QTMX,MIX,LNGTD,PEND,CMANNG,PRSN,TIPO,             
     # NC,Z,HH,V,H,QMX,phi,m
c	?????????????????????
       IF(MIX.EQ.0) GO TO 120                                                   
       IF(TIPO.EQ.RECT) GO TO 60                                                
	if (tipo.eq.trap) go to 55
       WRITE(3,5455) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,              
     # CMANNG,NC,Z,H,V,QMX
       LINEAS=LINEAS+1                                                          
       GO TO 40
c
c------trap--------------------------------------------------------
c
55     WRITE(3,5470) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,
     # CMANNG,NC,HH,Z,m,H,V,QMX
       LINEAS=LINEAS+1
       GO TO 40                                                                 
c
c------especial---------------------------------------------------
c
60     IF(CMANNG.NE.0) GO TO 70                                                 
       WRITE(3,5458) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,              
     # (BLANCO(I),I=1,7),NC,HH,Z,H,V,QMX
       LINEAS=LINEAS+1
       GO TO 40                                                                 
c
c------rect------------------------------------------------GO TO 75
c
70     WRITE(3,5460) CNDCTO,CUENCA,TRAMO,QTMX,MIX,LNGTD,PRSN,PEND,              
     # CMANNG,NC,HH,Z,H,V,QMX                                                   
c---------------------------------------------75     LINEAS=LINEAS+1
	lineas = lineas + 1
       GO TO 40                                                                 
80     WRITE(3,5280)                                                            
       GO TO 20                                                                 
100    WRITE(3,5280)                                                            
       WRITE(*,5360)                                                            
       STOP                                                                     
120    WRITE(3,5280)                                                            
       WRITE(*,5380)                                                            
       STOP                                                                     
5140   FORMAT('ULTIMA PAGINA DE LA PLANILLA ANTERIOR   (I2)')                   
5160   FORMAT('NOMBRE DE LA OBRA')                                              
5180   FORMAT(80A1)                                                             
5200   FORMAT(I2)                                                               
5220   FORMAT('1 CONSULBAIRES',T122,'PAGINA',I4,///)
5260   FORMAT(' ',T30,'OBRA :  ',80A1,/)                                        
5270   FORMAT(' ',T30,'DESAGUES PLUVIALES  -  METODO RACIONAL',/)
5280   FORMAT(' ',131('-'))
5300   FORMAT(' *   CONDUCTO     CUENCA  TRAMO  * GASTO   T   ',
     # ' LONG.   PEND.  ',3X,'n',3X,'*',5X,' SECCION DE CONDUCTOS  ',
     # 6X,'*TIRANTE VELOC.*GASTO EN*')
5320   FORMAT(' *',T34,'*  MAX   QMAX ',T49,
     # 'TRAMO    ',T64,'MANNING*',T106,'*',T121,'*SUMIDERO*')
5340   FORMAT(' *',T18,'   Nง   ',T34,'*  m3/s  min     m    ',
     # T71,'* TIPO  Nง    DIMENSIONES(m)       *   m     m/s  *',
     # '  l/s   *')
5360   FORMAT('                   FIN ARCHIVO IZQ')
5380   FORMAT('                   FIN ARCHIVO IMP')
5400   FORMAT(15A1,1x,5A1,1x,8A1)
5420   FORMAT(' ',131A1)
5450   FORMAT(F7.2,I4,F8.2,F9.5,F7.4,A1,A1,I4,3F7.2,F8.2,F9.2,f9.6,f6.2)
c5455   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I5,F9.2,2X,A1,F7.5,F8.4,
c-----# ' * CIRCULAR   ',I2,'  D=',F5.2,9X,'*',F6.2,F6.2,'  *',F7.0,' *')
5455   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I4,F8.2,1X,A1,F7.5,F7.4,
     # ' * CIRC ',I2,'  D=',F5.2,16X,' *',F6.2,F6.2,'  *',F7.0,' *')
c5458   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I5,F9.2,2X,A1,F7.5,8A1,
c-----# ' * RECT. F.P. ',I2,'  H=',F5.2,' B=',F5.2,' *',F6.2,F6.2,'  *',
5458   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I4,F8.2,1X,A1,F7.5,7A1,
     # ' * F.P. ',I2,'  H=',F5.2,' B=',F5.2,8X,' *',F6.2,F6.2,'  *',
     # F7.0,' *')                                                               
c5460   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I5,F9.2,2X,A1,F7.5,F8.4,
c-----# ' * RECTANGULAR',I2,'  H=',F5.2,' B=',F5.2,' *',F6.2,F6.2,'  *',
5460   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I4,F8.2,1X,A1,F7.5,F7.4,
     # ' * RECT ',I2,'  H=',F5.2,' B=',F5.2,8x,' *',F6.2,F6.2,
     # '  *',F7.0,' *')
5470   FORMAT(' *',15A1,1X,5A1,1X,8A1,' *',F7.2,I4,F8.2,1X,A1,F7.5,F7.4,
     # ' * TRAP ',I2,'  H=',F5.2,' B=',F5.2,' m=',F5.2,' *',F6.2,F6.2,
     # '  *',F7.0,' *')
       END                                                                      
