import math

def testingErrorHandling(number):
    try:
        
        
        result = 100 / number
        print(math.ceil(result))
    except ValueError:
        # Handles invalid number input
        print("You cannot divide by zero")
        
        
number = int(input("Enter a number: "))


testingErrorHandling(number)