import java.io.*; 
class Factorial{ 
public static void main(String args[])throws IOException 
{ 
BufferedReader br=new BufferedReader(new InputStreamReader(System.in)); 
System.out.println("Enter a number to find Factorial: "); 
int num=Integer.parseInt(br.readLine()); 
int i; 
int fact=1; 
for(i=1;i<=num;i++) 
{ 
fact=fact*i; 
} 
System.out.println("Factorial is: "+fact); 
} 
} 
