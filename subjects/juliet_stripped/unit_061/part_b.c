#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr)
{

    long * * dataPtr = (long * *)dataVoidPtr;

    long * data = (*dataPtr);

    printLongLine(data[0]);

}
