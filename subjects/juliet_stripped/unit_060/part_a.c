#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    char * data;

    data = NULL;
    data = (char *)malloc(100*sizeof(char));
    if (data == NULL) {exit(-1);}
    memset(data, 'A', 100-1);
    data[100-1] = '\0';

    printLine(data);

}

static void func_2()
{
    char * data;

    data = NULL;
    data = (char *)malloc(100*sizeof(char));
    if (data == NULL) {exit(-1);}
    memset(data, 'A', 100-1);
    data[100-1] = '\0';

    free(data);

    ;  
}

void func_3()
{
    func_1();
    func_2();
}
