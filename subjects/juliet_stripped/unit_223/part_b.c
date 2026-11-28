#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr)
{

    char * * dataPtr = (char * *)dataVoidPtr;

    char * data = (*dataPtr);

    printLine(data);

}

void func_3(void * dataVoidPtr)
{

    char * * dataPtr = (char * *)dataVoidPtr;

    char * data = (*dataPtr);

    ;  
}
