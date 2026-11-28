#include "std_testcase.h"

#include <wchar.h>

void func_1(long * * dataPtr)
{
    long * data = *dataPtr;

    printLongLine(data[0]);

}
