#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    char * data;

    data = NULL;
    if(globalReturnsTrueOrFalse())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    else
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    if(globalReturnsTrueOrFalse())
    {

        printLine(data);

    }
    else
    {

        ;  
    }
}
