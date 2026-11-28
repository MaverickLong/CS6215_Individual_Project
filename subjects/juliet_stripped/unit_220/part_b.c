#include "std_testcase.h"

#include <wchar.h>

void func_1(char * * dataPtr)
{
    char * data = *dataPtr;

    printLine(data);

}

void func_3(char * * dataPtr)
{
    char * data = *dataPtr;

    ;  
}
