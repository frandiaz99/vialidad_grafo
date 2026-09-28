C                                                                               
C  …ÕÕÕÕÕÕÕÕÕÕÕÕª
C  ∫  ESCORR1   ∫          PRIMERA PLANILLA  MODELO DE ESCORRENTIA
C  ∫  910318    ∫
C  »ÕÕÕÕÕÕÕÕÕÕÕÕº
       DIMENSION D(35),E(35),F(35),NOMBRE(80),A(5),C(5),CNDCTO(15),             
     : CUENCA(5),TRAMO(8),FORMLA(80),BLANCO(132),FORML2(80)
       REAL NUEVE,LNGTD                                                         
       INTEGER DATOS,PAGINA,T(5),FRMLA,TIEMPO
	character fl*80 (4), arsal*80
       DATA D/' T(','1) ','  A','(1)','   ','C(1',') *',' T(','2) ',            
     : '  A','(2)','   ','C(2',') *',' T(','3) ','  A','(3)','   ','C(3'        
     : ,') *',' T(','4) ','  A','(4)','   ','C(4',') *',' T(','5) ',            
     : '  A','(5)','   ','C(5',') *'/                                           
       DATA E/' MI','N  ','  H','A  ','   ','   ','  *',                        
     :        ' MI','N  ','  H','A  ','   ','   ','  *',                        
     :        ' MI','N  ','  H','A  ','   ','   ','  *',                        
     :        ' MI','N  ','  H','A  ','   ','   ','  *',                        
     :        ' MI','N  ','  H','A  ','   ','   ','  *'/                        
       DATA F/35*'---'/,NUEVE/'9'/,BLANCO/132*' '/                              
	write (*,'(''   Nombre del archivo de salidas'')')
      READ (*,'(A)') ARSAL
      OPEN (10,FILE=ARSAL)
	read(10,'(a80)') fl
	close (10)
	write(*,'(a80)') fl
       FRMLA=47                                                                 
       IZQ=55                                                                   
       DATOS=49
       OPEN (3,FILE='LPT1')
       OPEN (FRMLA,FILE= fl(1),RECL=80)
       OPEN (IZQ,FILE= fl(2),RECL=64)
       OPEN (DATOS,FILE= fl(4),RECL=128)
       K=1
       WRITE(*,1000)                                                            
       READ(*,1020) NN                                                          
       N=NN*7                                                                   
       PAGINA=1                                                                 
       READ(FRMLA,1120) NOMBRE                                                  
       READ(FRMLA,1120) FORMLA                                                  
       READ(FRMLA,1120) FORML2
       WRITE(*,1080)                                                            
       READ(*,1100) TIEMPO                                                      
       WRITE(3,1141) PAGINA
1141   FORMAT('              ',T105,'PAGINA',I3,/)
       WRITE(3,1201) NOMBRE
1201   FORMAT(' ',T30,'OBRA :  ',80A1,/)
       WRITE(3,1221)
1221   FORMAT(' ',T30,'DESAGöES PLUVIALES  -  METODO RACIONAL',/)
       WRITE(3,1240) TIEMPO                                                     
       WRITE(3,1260) FORMLA                                                     
       WRITE(3,1261) FORML2
       WRITE(3,1280)                                                            
       LINEAS=0
150    READ(IZQ,1360,end= 151) CNDCTO,CUENCA,TRAMO
c                              IF(CNDCTO(1).EQ.NUEVE) GO TO 200
	goto 152
151	CNDCTO(1)=NUEVE
	goto 200
152    IF(K.EQ.1) GO TO 210
       IF(LINEAS.LE.40) GO TO 250
200    GO TO (201,202,203,204,205),NN                                           
201    WRITE(3,1301) (F(I),I=1,N)                                               
       GO TO 209                                                                
202    WRITE(3,1302) (F(I),I=1,N)                                               
       GO TO 209                                                                
203    WRITE(3,1303) (F(I),I=1,N)                                               
       GO TO 209                                                                
204    WRITE(3,1304) (F(I),I=1,N)                                               
       GO TO 209                                                                
205    WRITE(3,1305) (F(I),I=1,N)                                               
209    IF(CNDCTO(1).EQ.NUEVE) GO TO 400
       LINEAS=0                                                                 
       PAGINA=PAGINA+1                                                          
       WRITE(3,1140) PAGINA                                                     
       WRITE(3,1200) NOMBRE                                                     
       WRITE(3,1220)                                                            
210    GO TO (211,212,213,214,215),NN                                           
211    WRITE(3,1301) (F(I),I=1,N)                                               
       WRITE(3,1321) (D(I),I=1,N)                                               
       WRITE(3,1341) (E(I),I=1,N)                                               
       WRITE(3,1301) (F(I),I=1,N)                                               
       GO TO 240                                                                
212    WRITE(3,1302) (F(I),I=1,N)                                               
       WRITE(3,1322) (D(I),I=1,N)                                               
       WRITE(3,1342) (E(I),I=1,N)                                               
       WRITE(3,1302) (F(I),I=1,N)                                               
       GO TO 240                                                                
213    WRITE(3,1303) (F(I),I=1,N)                                               
       WRITE(3,1323) (D(I),I=1,N)                                               
       WRITE(3,1343) (E(I),I=1,N)                                               
       WRITE(3,1303) (F(I),I=1,N)                                               
       GO TO 240                                                                
214    WRITE(3,1304) (F(I),I=1,N)                                               
       WRITE(3,1324) (D(I),I=1,N)                                               
       WRITE(3,1344) (E(I),I=1,N)                                               
       WRITE(3,1304) (F(I),I=1,N)                                               
       GO TO 240                                                                
215    WRITE(3,1305) (F(I),I=1,N)                                               
       WRITE(3,1325) (D(I),I=1,N)                                               
       WRITE(3,1345) (E(I),I=1,N)                                               
       WRITE(3,1305) (F(I),I=1,N)                                               
C240    LINEAS=LINEAS+4
 240  CONTINUE
       K=5                                                                      
250    READ(DATOS,1380) LNGTD,(T(I),A(I),C(I),I=1,NN)                           
       IF(CNDCTO(1).EQ.BLANCO(1)) GO TO 300                                     
       WRITE(3,1420) (BLANCO(I),I=1,N)                                          
       LINEAS=LINEAS+1                                                          
300    GO TO (301,302,303,304,305),NN                                           
301    WRITE(3,1401) CNDCTO,CUENCA,(T(I),A(I),C(I),I=1,NN)                      
       GO TO 350                                                                
302    WRITE(3,1402) CNDCTO,CUENCA,(T(I),A(I),C(I),I=1,NN)                      
       GO TO 350                                                                
303    WRITE(3,1403) CNDCTO,CUENCA,(T(I),A(I),C(I),I=1,NN)                      
       GO TO 350                                                                
304    WRITE(3,1404) CNDCTO,CUENCA,(T(I),A(I),C(I),I=1,NN)                      
       GO TO 350                                                                
305    WRITE(3,1405) CNDCTO,CUENCA,(T(I),A(I),C(I),I=1,NN)                      
350    LINEAS=LINEAS+1                                                          
       GO TO 150                                                                
400    WRITE(*,1160) PAGINA                                                     
       WRITE(FRMLA,1100) PAGINA                                                 
1000   FORMAT('  NUMERO DE SUPERFICIES  (I1)')
1020   FORMAT(I1)                                                               
1040   FORMAT('NOMBRE DE LA OBRA')                                              
1060   FORMAT(80A1)                                                             
1080   FORMAT('  NUMERO DE A•OS DE RECURRENCIA  (I2)')
1100   FORMAT(I2)                                                               
1120   FORMAT(80A1)                                                             
1140   FORMAT('1             ',T105,'PAGINA',I3,////)
1160   FORMAT(' ULTIMA PAGINA',I4)                                              
1200   FORMAT(' ',T30,'OBRA :  ',80A1,/)                                        
1220   FORMAT(' ',T30,'DESAGöES PLUVIALES  -  METODO RACIONAL',////)
1240   FORMAT(T6,' INTENSIDADES DE PRECIPITACION (I en mm/h) EN FUNCION'
     : ' DE LA DURACION (d en min) PARA ',I2,' A•OS DE RECURRENCIA',/)
1260   FORMAT(' ',T10,80A1)
1261   FORMAT(' ',T10,80A1/)
1280   FORMAT(T6,' T(I) = TIEMPO DE CONCENTRACION PARA LA ISOCRONA I',/,
     :        T6,' A(I) = AREA CORRESPONDIENTE A LA ISOCRONA I',/,
     :        T6,' C(I) = COEFICIENTE DE ESCORRENTIA PARA A(I)',/)
1301   FORMAT(' ',T40,25('-'),5(7A3))                                           
1321   FORMAT(' ',T40,'*     CONDUCTO   *CUENCA*',5(7A3))                       
1341   FORMAT(' ',T40,'*',T57,'*  NRO *',5(7A3))                                
1302   FORMAT(' ',T30,25('-'),5(7A3))                                           
1322   FORMAT(' ',T30,'*     CONDUCTO   *CUENCA*',5(7A3))                       
1342   FORMAT(' ',T30,'*',T47,'*  NRO *',5(7A3))                                
1303   FORMAT(' ',T20,25('-'),5(7A3))                                           
1323   FORMAT(' ',T20,'*     CONDUCTO   *CUENCA*',5(7A3))                       
1343   FORMAT(' ',T20,'*',T37,'*  NRO *',5(7A3))                                
1304   FORMAT(' ',T10,25('-'),5(7A3))                                           
1324   FORMAT(' ',T10,'*     CONDUCTO   *CUENCA*',5(7A3))                       
1344   FORMAT(' ',T10,'*',T27,'*  NRO *',5(7A3))                                
1305   FORMAT(' ',25('-'),5(7A3))                                               
1325   FORMAT(' *     CONDUCTO   *CUENCA*',5(7A3))                              
1345   FORMAT(' *',T19,'*  NRO *',5(7A3))                                       
1360   FORMAT(15A1,1x,5A1,1x,8A1)
1380   FORMAT(F8.2,I3,2F7.2,I3,2F7.2,I3,2F7.2,I3,2F7.2,I3,2F7.2)                
1401   FORMAT(' ',T40,'*',15A1,' *',5A1,' *',I4,F8.2,F7.2,' *',I4,F8.2,         
     : F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *')         
1402   FORMAT(' ',T30,'*',15A1,' *',5A1,' *',I4,F8.2,F7.2,' *',I4,F8.2,         
     : F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *')         
1403   FORMAT(' ',T20,'*',15A1,' *',5A1,' *',I4,F8.2,F7.2,' *',I4,F8.2,         
     : F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *')         
1404   FORMAT(' ',T10,'*',15A1,' *',5A1,' *',I4,F8.2,F7.2,' *',I4,F8.2,         
     : F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *')         
1405   FORMAT(' *',15A1,' *',5A1,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,           
     : ' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *',I4,F8.2,F7.2,' *')              
1420   FORMAT('  ',132A1)                                                       
       STOP                                                                     
       END                                                                      
