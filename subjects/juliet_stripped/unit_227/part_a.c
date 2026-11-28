#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    char * data;

    data = NULL;
    if(globalTrue)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(globalTrue)
    {

        printLine(data);

    }
}
