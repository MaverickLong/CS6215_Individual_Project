#include "std_testcase.h"

#include <wchar.h>

void func_1(wchar_t * * dataPtr)
{
    wchar_t * data = *dataPtr;

    printWLine(data);

}

void func_3(wchar_t * * dataPtr)
{
    wchar_t * data = *dataPtr;

    ;  
}
