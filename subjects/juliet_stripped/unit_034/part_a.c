#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    data = (twoIntsStruct *)malloc(100*sizeof(twoIntsStruct));
    if (data == NULL) {exit(-1);}
    {
        size_t i;
        for(i = 0; i < 100; i++)
        {
            data[i].intOne = 1;
            data[i].intTwo = 2;
        }
    }

    printStructLine(&data[0]);

}

static void func_2()
{
    twoIntsStruct * data;

    data = NULL;
    data = (twoIntsStruct *)malloc(100*sizeof(twoIntsStruct));
    if (data == NULL) {exit(-1);}
    {
        size_t i;
        for(i = 0; i < 100; i++)
        {
            data[i].intOne = 1;
            data[i].intTwo = 2;
        }
    }

    free(data);

    ;  
}

void func_3()
{
    func_1();
    func_2();
}
