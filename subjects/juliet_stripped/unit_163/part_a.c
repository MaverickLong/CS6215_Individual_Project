#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    char * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
        break;
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        printLine(data);

        break;
    default:

        printLine("text");
        break;
    }
}
