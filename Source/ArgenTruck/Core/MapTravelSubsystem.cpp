// MapTravelSubsystem.cpp
// Comando ArgenTruck.Mapa N: guarda (al salir del mapa, como siempre), funde a negro con la pantalla de carga y abre el otro.

#include "Core/MapTravelSubsystem.h"
#include "ArgenTruck.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "UI/Menu/FrontEndComponent.h"

namespace
{
	FAutoConsoleCommandWithWorldAndArgs CmdMapa(
		TEXT("ArgenTruck.Mapa"),
		TEXT("Viaja a otro mapa (lista en DefaultGame.ini): 1 = provincia (donde quedó el camión), 2 = prueba de la ciudad."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
			UMapTravelSubsystem* Travel = GI ? GI->GetSubsystem<UMapTravelSubsystem>() : nullptr;
			const int32 Index = Args.Num() ? FCString::Atoi(*Args[0]) : 0;
			if (!Travel || !Travel->TravelTo(World, Index))
			{
				const UMapTravelSettings* Settings = GetDefault<UMapTravelSettings>();
				for (int32 I = 0; I < Settings->Maps.Num(); ++I)
				{
					UE_LOG(LogArgenTruck, Display, TEXT("ArgenTruck.Mapa %d = %s (%s)"), I + 1, *Settings->Maps[I].Name, *Settings->Maps[I].Map);
				}
			}
		}));
}

FString UMapTravelSubsystem::GetMapPath(int32 Index)
{
	const UMapTravelSettings* Settings = GetDefault<UMapTravelSettings>();
	return Settings->Maps.IsValidIndex(Index - 1) ? Settings->Maps[Index - 1].Map : FString();
}

bool UMapTravelSubsystem::TravelTo(UWorld* World, int32 Index, const FString& ExtraOptions)
{
	const UMapTravelSettings* Settings = GetDefault<UMapTravelSettings>();
	if (!World || !Settings->Maps.IsValidIndex(Index - 1))
	{
		return false;
	}
	Pending = Settings->Maps[Index - 1];
	Pending.Options += ExtraOptions;
	UE_LOG(LogArgenTruck, Display, TEXT("Viajando a %s (%s%s)"), *Pending.Name, *Pending.Map, *Pending.Options);
	if (UFrontEndComponent* FrontEnd = UFrontEndComponent::Get(World); FrontEnd && FrontEnd->BeginTravel())
	{
		return true;   // el menú funde a negro, muestra la carga y llama a OpenNow
	}
	OpenNow(World);
	return true;
}

void UMapTravelSubsystem::OpenNow(UWorld* World)
{
	if (!World || Pending.Map.IsEmpty())
	{
		return;
	}
	bArriving = true;
	// Al cerrarse este mapa, el PlayerController guarda su partida (EndPlay), como al salir del juego.
	// OpenLevel agrega el primer "?": "?Inicio=Ciudad?SinPartida" -> "Inicio=Ciudad?SinPartida".
	FString Options = Pending.Options.TrimStartAndEnd();
	Options.RemoveFromStart(TEXT("?"));
	UGameplayStatics::OpenLevel(World, FName(*Pending.Map), true, Options);
	Pending = FMapTravelEntry();
}

bool UMapTravelSubsystem::ConsumeArrival()
{
	const bool bWas = bArriving;
	bArriving = false;
	return bWas;
}
