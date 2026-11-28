#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr)
{

    int64_t * * dataPtr = (int64_t * *)dataVoidPtr;

    int64_t * data = (*dataPtr);

    printLongLongLine(data[0]);

}

void func_3(void * dataVoidPtr)
{

    int64_t * * dataPtr = (int64_t * *)dataVoidPtr;

    int64_t * data = (*dataPtr);

    ;  
}
