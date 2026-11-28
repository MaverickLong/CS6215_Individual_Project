#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr)
{

    wchar_t * * dataPtr = (wchar_t * *)dataVoidPtr;

    wchar_t * data = (*dataPtr);

    printWLine(data);

}

void func_3(void * dataVoidPtr)
{

    wchar_t * * dataPtr = (wchar_t * *)dataVoidPtr;

    wchar_t * data = (*dataPtr);

    ;  
}
