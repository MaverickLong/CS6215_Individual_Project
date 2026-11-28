#include "std_testcase.h"

#include <wchar.h>

void func_1(int * * dataPtr)
{
    int * data = *dataPtr;

    printIntLine(data[0]);

}

void func_3(int * * dataPtr)
{
    int * data = *dataPtr;

    ;  
}
