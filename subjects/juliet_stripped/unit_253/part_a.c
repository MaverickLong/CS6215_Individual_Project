#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(8)
    {
    case 7:

        printLine("text");
        break;
    default:

        ;  
        break;
    }
}

static void func_2()
{
    twoIntsStruct * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        ;  
        break;
    default:

        printLine("text");
        break;
    }
}

static void func_3()
{
    twoIntsStruct * data;

    data = NULL;
    switch(5)
    {
    case 6:

        printLine("text");
        break;
    default:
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
    switch(7)
    {
    case 7:

        printStructLine(&data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}

static void func_4()
{
    twoIntsStruct * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        printStructLine(&data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
