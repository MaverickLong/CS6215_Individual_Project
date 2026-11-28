#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

void func_2()
{
    char * data;

    data = NULL;
    data = (char *)malloc(100*sizeof(char));
    if (data == NULL) {exit(-1);}
    memset(data, 'A', 100-1);
    data[100-1] = '\0';

    free(data);
    func_1(&data);
}
