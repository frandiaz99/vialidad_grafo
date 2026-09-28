c
c
c
	subroutine intrvl(func,xu,xd,paso,cotasup)
c
100	xu=xd
	y1=func(xu)
	sign1=sign(1.,y1)
	xd=xu+paso
	if (xd .gt. cotasup) then
           write (*,'('' cota superior sin encontrar cero (intrvl)'')')
	   stop
	endif
	y2=func(xd)
	sign2=sign(1.,y2)
	if (sign1 .eq. sign2) go to 100
	return
	end
