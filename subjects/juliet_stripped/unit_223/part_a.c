#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

static void func_2()
{
    char * data;

    data = NULL;
    data = (char *)malloc(100*sizeof(char));
    if (data == NULL) {exit(-1);}
    memset(data, 'A', 100-1);
    data[100-1] = '\0';

    func_1(&data);
}

void func_3(void * dataVoidPtr);

static void func_4()
{
    char * data;

    data = NULL;
    data = (char *)malloc(100*sizeof(char));
    if (data == NULL) {exit(-1);}
    memset(data, 'A', 100-1);
    data[100-1] = '\0';

    free(data);
    func_3(&data);
}

void func_5()
{
    func_2();
    func_4();
}
