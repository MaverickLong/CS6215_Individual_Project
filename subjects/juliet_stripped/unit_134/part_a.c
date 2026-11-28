#include "std_testcase.h"

#include <wchar.h>

void func_1(twoIntsStruct * * data);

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

    func_1(&data);
}

void func_3(twoIntsStruct * * data);

static void func_4()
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
    func_3(&data);
}

void func_5()
{
    func_2();
    func_4();
}
