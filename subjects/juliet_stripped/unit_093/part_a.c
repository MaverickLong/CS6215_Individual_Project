#include "std_testcase.h"

static char * func_1(char * aString)
{
    size_t i = 0;
    size_t j;
    char * reversedString = NULL;
    if (aString != NULL)
    {
        i = strlen(aString);
        reversedString = (char *) malloc(i+1);
        if (reversedString == NULL) {exit(-1);}
        for (j = 0; j < i; j++)
        {
            reversedString[j] = aString[i-j-1];
        }
        reversedString[i] = '\0';

        free(reversedString);
        return reversedString;
    }
    else
    {
        return NULL;
    }
}

static const int STATIC_CONST_TRUE = 1;  
static const int STATIC_CONST_FALSE = 0;  

void func_2()
{
    if(STATIC_CONST_TRUE)
    {
        {

            char * reversedString = func_1("text");
            printLine(reversedString);

        }
    }
}
