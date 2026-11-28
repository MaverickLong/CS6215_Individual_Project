#include "std_testcase.h"

#include <wchar.h>

void func_1(int64_t * * dataPtr)
{
    int64_t * data = *dataPtr;

    printLongLongLine(data[0]);

}
