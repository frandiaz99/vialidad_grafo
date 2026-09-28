C..........................................................................
C	METODO DICOTOMICO  (historicamente conocido como de la pulga)
C       ARGUMENTOS:
C
C	FUNC: FUNCTION provista por el usuario que eval£a la funci¢n igualada
C	      a cero, con un £nico argumento. (si hay parametros particulares
C	      se pasan en COMMON entre el programa de llamada y la FUNCTION
C	      de usuario).
C	      El programa del usuario debe tener una sentencia EXTERNAL con
C	      el nombre de la FUNCTION.
C       XU:   
C       XD:   cotas de la variable (la funci¢n debe estar definida en todo 
C             el intervalo (XU,XD) ).
C       ERX:  error admisible en la variable.
C       ERF:  error admisible en la funci¢n.
C             (corta al satisfacerse el primero).
C       MSG:  en retorno
C             = 0         XU,XD no acotan (devuelve 0.0)
C             = 1         corte por ERX
C             = 2         corte por ERF
C..........................................................................
C
	FUNCTION DCTMC (FUNC,XU,XD,erx,erf,msg,x1,x2,y)
C..........................................................................
	DCTMC = 0.0
	X1 = XU
	X2 = XD
	Y1 = FUNC(X1)
	Y2 = FUNC(X2)
	SIGNO1 = SIGN(1.,Y1)
	SIGNO2 = SIGN(1.,Y2)
	IF (SIGNO1 .EQ. SIGNO2) GO TO 40
10	DCTMC = (X1+X2)/2.
	IF (ABS(X1-X2) .LT. ERX) GO TO 60
	Y = FUNC(DCTMC)
	IF (ABS(Y) .LT. ERF) GO TO 70
	IF (SIGN(1.,Y) - SIGNO1) 30,20,30
20	X1 = DCTMC
	GO TO 10
30	X2 = DCTMC
	GO TO 10
40	MSG = 0
50	RETURN
60	MSG = 1
	GO TO 50
70	MSG = 2
	GO TO 50
	END
c***********************************************************************






