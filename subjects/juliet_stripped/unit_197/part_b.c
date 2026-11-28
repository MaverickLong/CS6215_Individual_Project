#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr)
{

    int * * dataPtr = (int * *)dataVoidPtr;

    int * data = (*dataPtr);

    printIntLine(data[0]);

}

void func_3(void * dataVoidPtr)
{

    int * * dataPtr = (int * *)dataVoidPtr;

    int * data = (*dataPtr);

    ;  
}
