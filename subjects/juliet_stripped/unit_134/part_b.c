#include "std_testcase.h"

#include <wchar.h>

void func_1(twoIntsStruct * * dataPtr)
{
    twoIntsStruct * data = *dataPtr;

    printStructLine(&data[0]);

}

void func_3(twoIntsStruct * * dataPtr)
{
    twoIntsStruct * data = *dataPtr;

    ;  
}
