#include "std_testcase.h"

#include <wchar.h>

static int staticTrue = 1;  
static int staticFalse = 0;  

void func_1()
{
    wchar_t * data;

    data = NULL;
    if(staticTrue)
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

        free(data);
    }
    if(staticTrue)
    {

        printWLine(data);

    }
}
