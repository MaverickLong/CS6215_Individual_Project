#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr)
{

    twoIntsStruct * * dataPtr = (twoIntsStruct * *)dataVoidPtr;

    twoIntsStruct * data = (*dataPtr);

    printStructLine(&data[0]);

}

void func_3(void * dataVoidPtr)
{

    twoIntsStruct * * dataPtr = (twoIntsStruct * *)dataVoidPtr;

    twoIntsStruct * data = (*dataPtr);

    ;  
}
