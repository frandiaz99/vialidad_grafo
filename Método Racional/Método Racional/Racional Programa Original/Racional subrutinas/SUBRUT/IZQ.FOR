C                                                                               
C                                                                               
C   FIZQ         ENTRADA DE DATOS PARA EL MODELO DE ESCORRENTIA  ษออออป
C   ษออออออออป                                                   บ    บ
C   บ 910318 บ   COLUMNA IZQUIERDA (CONDUCTO, CUENCA, TRAMO)     บ    บ
C   ศออออออออผ                                                   ศออออผ
       DIMENSION CNDCTO(15),CUENCA(5),TRAMO(8)                                  
       REAL NUEVE                                                               
c       INTEGER T
       DATA NUEVE/'9'/                                                          
       IZQ=55                                                                   
       OPEN (IZQ,FILE='   ',RECL=64)
c       K=0
c       WRITE(*,100)
c       READ(*,110) T
       WRITE(*,115)                                                             
       WRITE(*,120)                                                             
10     READ(*,150) CNDCTO,CUENCA,TRAMO                                          
       IF(CNDCTO(1).EQ.NUEVE) GO TO 260
       WRITE(IZQ,150) CNDCTO,CUENCA,TRAMO
c       K=K+1
       GO TO 10                                                                 
c50     NN=T-K
c       DO 80 I=1,NN
c80     WRITE(IZQ,180) NUEVE
c100    FORMAT('TAMANO DEL ARCHIVO  (I4)')
c110    FORMAT(I4)
115    FORMAT('LEE CNDCTO,CUENCA,TRAMO.   PARA SALIR TIPEAR  9 ')               
120    FORMAT(' ',15('-'),'*',5('-'),'*',8('-'),'*')
150    FORMAT(15A1,1x,5A1,1x,8A1)
c180    FORMAT(A1)
260    STOP                                                                     
       END                                                                      
