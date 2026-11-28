#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    while(1)
    {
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
        break;
    }
    while(1)
    {

        ;  
        break;
    }
}

static void func_2()
{
    twoIntsStruct * data;

    data = NULL;
    while(1)
    {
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

        break;
    }
    while(1)
    {

        printStructLine(&data[0]);

        break;
    }
}

void func_3()
{
    func_1();
    func_2();
}
