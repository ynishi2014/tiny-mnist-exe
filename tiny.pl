#!/usr/bin/perl
$W=pack"H*","21d31f8db0b3bbb5a1597957719df3bf5f901ae6a677dd0c534765aa894bbe96dea684c89c5855461fbb417d888de31e9162bb843bd76ab26a9d23e987ca47e53bd841b92aabf7c907d0c667b976f0eb0972c6";$t=`stty -g`;system"stty -icanon -echo -isig";$|=1;print"\e[?1002;1049h\e[?25l";
@F=(31599,29850,29671,31207,18925,31183,31695,18727,31727,31215);sub c{@X=(0)x1200;$A=-1}c;
sub H{my($i,$s)=@_;$s*($X[$i+1]-$X[$i-1])+$X[$i+32]-$X[$i-32]}
sub K{my@S;my($m,$q,$r)=(0)x3;my@P=grep$X[$_],0..1199;$m+=$X[$_],$q+=$X[$_]*($_>>5),$r+=$X[$_]*($_&31)for@P;$q=int(8*$q/$m)-112;$r=int(8*$r/$m)-112;
for$k(0..length($W)-1){$a=$k%3;$j=int$k/3;$s=$j%2?-1:1;$j>>=1;$t2=0;for$i(@P){$n=0;$t2+=$X[$i]*$_*cos((27*($j%3)*(8*($i>>5)-$q)+14*int($j/3)*(8*($i&31)-$r)+2016*$a*$n++)*atan2(0,-1)/3024)for-2*H($i,-$s)*($s+1),H($i+32,$s)-H($i-32,$s),H($i+1,$s)-H($i-1,$s)}
$w=1;$c=ord substr$W,$k,1;for$d(1..20){{use integer;$w*=$c}$S[$d-11]+=$t2*$w if$d>10}}(sort{$S[$a]<=>$S[$b]}0..9)[0]}
while(1){print"\e[H";for$y(0..19){print+(map{($X[$y*32+$_+231]?"█":"░")x2}0..19)," ",(map{(($A<0?0:$F[$A])>>(int($y/4)*3+$_)&1?"█":"░")x8}0..2),"\n"}print"left: draw  right: clear  any key: quit";
sysread(STDIN,$e,6)==6||last;(undef,undef,undef,$b,$x,$y)=unpack"C6",$e;next if$b>95;c if$b%4==2;$x=$x-33>>1;$y-=33;next if$b%4||$x>19||$y>19||$y<0;$X[$y*32+$x+231+$_]=255for 0,1,32,33;$A=K}
print"\e[?1002;1049l\e[?25h";system"stty $t"
