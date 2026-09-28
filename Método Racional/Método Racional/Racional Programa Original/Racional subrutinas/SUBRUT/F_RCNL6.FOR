C_____________________________________________________________________
C                            functions
C                      para el programa RCNL
C_____________________________________________________________________
C
       FUNCTION FRECT1(H)
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /base/B
       FRECT1=Q-1./CMANNG/(B+2*H)**(2./3)*PEND**0.5*(B*H)**(5./3)
       RETURN                                                                   
       END
C
C
C
       FUNCTION FRECT2(B)
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /tirante/H
       FRECT2=Q-1./CMANNG/(B+2*H)**(2./3)*PEND**0.5*(B*H)**(5./3)
       RETURN                                                                   
       END
C                                                                               
C                                                                               
C                                                                               
       FUNCTION FCIRC(PHI)
       COMMON /CIRC/Q,CMANNG,PEND,D
	data pi / 3.14159 /
       FCIRC=Q-(PI/4.-1/8.*(PHI-SIN(PHI)))**(5./3)/
     #       CMANNG*PEND**0.5*D**(8./3)/(PI-PHI/2.)**(2./3)
       RETURN                                                                   
       END
C
C
C
       FUNCTION FTRAP1(H)
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /base/B
       COMMON /talud/m
       REAL m
       FTRAP1=Q-1./CMANNG/(B+2*H*SQRT(1+m**2))**(2./3)*
     &          PEND**0.5*(B*H+m*H**2)**(5./3)
       RETURN                                                                   
       END
C
C
C
       FUNCTION FTRAP2(B)
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /tirante/H
       COMMON /talud/m
       REAL m
       FTRAP2=Q-1./CMANNG/(B+2*H*SQRT(1+m**2))**(2./3)*
     &          PEND**0.5*(B*H+m*H**2)**(5./3)
       RETURN                                                                   
       END
C                                                                               
C                                                                               
C                                                                               
       FUNCTION FTRAP3(m)
       COMMON /CIRC/Q,CMANNG,PEND,D
       COMMON /base/B
       COMMON /tirante/H
       REAL m
       FTRAP3=Q-1./CMANNG/(B+2*H*SQRT(1+m**2))**(2./3)*
     &          PEND**0.5*(B*H+m*H**2)**(5./3)
       RETURN                                                                   
       END
C                                                                               
C                                                                               
C                                                                               
