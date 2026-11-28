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

        return reversedString;
    }
    else
    {
        return NULL;
    }
}

static int staticReturnsTrue()
{
    return 1;
}

static int staticReturnsFalse()
{
    return 0;
}

static void func_2()
{
    if(staticReturnsFalse())
    {

        printLine("text");
    }
    else
    {
        {

            char * reversedString = func_1("text");
            printLine(reversedString);

        }
    }
}

static void func_3()
{
    if(staticReturnsTrue())
    {
        {

            char * reversedString = func_1("text");
            printLine(reversedString);

        }
    }
}

void func_4()
{
    func_2();
    func_3();
}
