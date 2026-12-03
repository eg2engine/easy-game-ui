class FixServerController extends ServerController;
event NetRecv_StartStun()
{
    if (Character(Pawn) == None || Pawn.bDeleteMe || Pawn.Controller != Self)
        return;
    Character(Pawn).PlayAnimAction('Idle',1,0.1);
}
