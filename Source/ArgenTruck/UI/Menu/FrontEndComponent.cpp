// FrontEndComponent.cpp
// Estados del menú (pantalla inicial, menú, carga, jugando), lo que se carga en cada pantalla y los fundidos.

#include "UI/Menu/FrontEndComponent.h"
#include "UI/Menu/MenuCameraRig.h"
#include "UI/Menu/MenuStyle.h"
#include "UI/Menu/SFrontEndWidget.h"
#include "Core/ArgenTruckPlayerController.h"
#include "Core/MapTravelSubsystem.h"
#include "Core/NewGameSpec.h"
#include "World/Garage/GarageTypes.h"
#include "Core/SaveGameSubsystem.h"
#include "Engine/AssetManager.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StreamableManager.h"
#include "Engine/Texture2D.h"
#include "EngineUtils.h"
#include "Gameplay/Economy/WalletSubsystem.h"
#include "Geo/GeoReference.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "ShaderPipelineCache.h"
#include "Traffic/TrafficSubsystem.h"
#include "Vehicles/TruckVehicle.h"
#include "World/DayNightCycle.h"
#include "World/FieldDressing.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

#define LOCTEXT_NAMESPACE "ArgenTruckMenu"

namespace
{
	TAutoConsoleVariable<int32> CVarMenu(
		TEXT("ArgenTruck.Menu"), 1,
		TEXT("Pantalla inicial y menú al empezar: 1 = sí (normal), 0 = directo a manejar (pruebas por script). Se lee al empezar Play."));

	constexpr float MaxScreenSeconds = 90.f;   // por si algo no termina de cargar nunca: sigue igual
}

UFrontEndComponent::UFrontEndComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bTickEvenWhenPaused = true;   // el menú pausa el juego, pero sigue funcionando
}

UFrontEndComponent* UFrontEndComponent::Get(const UObject* WorldContextObject)
{
	const UWorld* World = WorldContextObject ? WorldContextObject->GetWorld() : nullptr;
	const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
	return PC ? PC->FindComponentByClass<UFrontEndComponent>() : nullptr;
}

void UFrontEndComponent::BeginPlay()
{
	Super::BeginPlay();
	APlayerController* PC = Cast<APlayerController>(GetOwner());
	if (!PC || !PC->IsLocalController() || !GetWorld()->IsGameWorld() || CVarMenu.GetValueOnGameThread() <= 0 || !GEngine->GameViewport)
	{
		State = EFrontEndState::Playing;
		FadeAlpha = 0.f;
		SetComponentTickEnabled(false);
		return;
	}
	Widget = SNew(SFrontEndWidget).Owner(this);
	GEngine->GameViewport->AddViewportWidgetContent(Widget.ToSharedRef(), 50);

	// Imágenes de la pantalla de carga: se cargan en segundo plano durante la pantalla inicial.
	if (Style && Style->LoadingImages.Num())
	{
		TArray<FSoftObjectPath> Paths;
		for (const TSoftObjectPtr<UTexture2D>& Image : Style->LoadingImages)
		{
			Paths.Add(Image.ToSoftObjectPath());
		}
		ImagesHandle = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
	}
	if (Style && Style->Tips)
	{
		TipRows = Style->Tips->GetRowNames();
		// Orden al azar (siempre distinto): así no arranca siempre con el mismo dato.
		FRandomStream Rng(static_cast<int32>(FDateTime::Now().GetTicks() % MAX_int32));
		for (int32 I = TipRows.Num() - 1; I > 0; --I)
		{
			TipRows.Swap(I, Rng.RandRange(0, I));
		}
	}
	// Llegando de otro mapa (ArgenTruck.Mapa): sin pantalla inicial ni menú, directo a la carga (desde negro).
	UMapTravelSubsystem* Travel = GetWorld()->GetGameInstance() ? GetWorld()->GetGameInstance()->GetSubsystem<UMapTravelSubsystem>() : nullptr;
	if (Travel && Travel->ConsumeArrival())
	{
		State = EFrontEndState::Loading;
		EnterState(EFrontEndState::Loading);
		return;
	}
	State = EFrontEndState::Splash;
	EnterState(EFrontEndState::Splash);
}

bool UFrontEndComponent::BeginTravel()
{
	if (bFadingOut || !Widget.IsValid() || (State != EFrontEndState::Playing && State != EFrontEndState::Menu && State != EFrontEndState::Intro))
	{
		return false;
	}
	bTraveling = true;
	GoTo(EFrontEndState::Loading, 0.8f);
	return true;
}

void UFrontEndComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Widget.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(Widget.ToSharedRef());
	}
	Widget.Reset();
	if (ImagesHandle.IsValid())
	{
		ImagesHandle->CancelHandle();
	}
	Super::EndPlay(Reason);
}

void UFrontEndComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	// Reloj real (el del juego se detiene en pausa). Ejemplo: 1/60 s por cuadro aunque el juego esté en pausa.
	const float Dt = FMath::Min(FApp::GetDeltaTime(), 0.1);
	StateTime += Dt;

	// Fundido: oscurece hasta negro, cambia de pantalla y aclara.
	if (bFadingOut)
	{
		FadeAlpha = FMath::Min(1.f, FadeAlpha + FadeSpeed * Dt);
		if (FadeAlpha >= 1.f)
		{
			if (bQuitAfterFade)
			{
				UKismetSystemLibrary::QuitGame(GetWorld(), Cast<APlayerController>(GetOwner()), EQuitPreference::Quit, false);
				bQuitAfterFade = false;
				return;
			}
			bFadingOut = false;
			if (bPendingSwitch)
			{
				bPendingSwitch = false;
				EnterState(PendingState);
			}
		}
	}
	else
	{
		FadeAlpha = FMath::Max(0.f, FadeAlpha - FadeSpeed * Dt);
	}

	if (State == EFrontEndState::Splash)
	{
		UpdateSplash(Dt);
	}
	else if (State == EFrontEndState::Loading)
	{
		UpdateLoading(Dt);
	}
	else if (State == EFrontEndState::Intro)
	{
		UpdateIntro();
	}
}

void UFrontEndComponent::GoTo(EFrontEndState NewState, float FadeSeconds)
{
	PendingState = NewState;
	bPendingSwitch = true;
	bFadingOut = true;
	FadeSpeed = 2.f / FMath::Max(FadeSeconds, 0.1f);   // la mitad oscurece y la mitad aclara
}

void UFrontEndComponent::EnterState(EFrontEndState NewState)
{
	State = NewState;
	StateTime = 0.f;
	Progress = 0.f;
	APlayerController* PC = Cast<APlayerController>(GetOwner());
	if (!PC)
	{
		return;
	}
	switch (NewState)
	{
	case EFrontEndState::Splash:
	case EFrontEndState::Loading:
		// Cargando: nada de control del jugador ni mouse; el mundo anda (se carga) detrás de la pantalla.
		SetMenuMode(false);
		PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Widget));
		PC->bShowMouseCursor = false;
		ImageTime = 0.f;
		TipTime = 0.f;
		break;
	case EFrontEndState::Menu:
		SetMenuMode(true);
		PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Widget).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
		PC->bShowMouseCursor = true;
		if (Widget.IsValid())
		{
			Widget->CloseSection();
		}
		break;
	case EFrontEndState::Playing:
		SetMenuMode(false);
		PC->SetInputMode(FInputModeGameOnly());
		PC->bShowMouseCursor = false;
		bHasDriven = true;
		break;
	case EFrontEndState::NewGame:
		// Como el menú (juego en pausa, el camión de fondo), con el cursor en el nombre de la empresa.
		SetMenuMode(true);
		PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Widget).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
		PC->bShowMouseCursor = true;
		if (Widget.IsValid())
		{
			Widget->FocusNewGame();
		}
		break;
	case EFrontEndState::Intro:
		// Pantalla negra con la cinemática; el juego sigue en pausa detrás.
		PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Widget));
		PC->bShowMouseCursor = false;
		bIntroFinished = false;
		break;
	}
}

void UFrontEndComponent::ToggleMenu()
{
	if (bFadingOut)
	{
		return;   // ya está cambiando de pantalla
	}
	if (State == EFrontEndState::Playing)
	{
		GoTo(EFrontEndState::Menu, 0.4f);
	}
	else if (State == EFrontEndState::Menu)
	{
		GoDriving();
	}
}

void UFrontEndComponent::GoDriving()
{
	if (State != EFrontEndState::Menu || bFadingOut || !CanContinue())
	{
		return;
	}
	// La primera vez, la pantalla de carga (mapa alrededor, tránsito, campo); después de un ESC, directo.
	GoTo(bHasDriven ? EFrontEndState::Playing : EFrontEndState::Loading, bHasDriven ? 0.5f : 0.8f);
}

void UFrontEndComponent::OpenSection(int32 Index)
{
	if (Widget.IsValid())
	{
		Widget->SetSection(Index);
	}
}

const UNewGameSpec* UFrontEndComponent::GetNewGameSpec() const
{
	return Style ? Style->NewGame.Get() : nullptr;
}

const UGarageCatalog* UFrontEndComponent::GetGarageCatalog() const
{
	const UNewGameSpec* Spec = GetNewGameSpec();
	return Spec ? Spec->Garages.Get() : nullptr;
}

TArray<const FGarageSite*> UFrontEndComponent::GetStartSites() const
{
	TArray<const FGarageSite*> Out;
	const UNewGameSpec* Spec = GetNewGameSpec();
	if (const UGarageCatalog* Catalog = GetGarageCatalog())
	{
		for (const FGarageSite& Site : Catalog->Sites)
		{
			if (Site.Province == Spec->StartProvince)
			{
				Out.Add(&Site);
			}
		}
	}
	// Por nombre, sin importar tildes ni mayúsculas. Ejemplo: Agustín Roca, Arrecifes, Bayauca...
	Out.Sort([](const FGarageSite& A, const FGarageSite& B) { return A.Town.Compare(B.Town, ESearchCase::IgnoreCase) < 0; });
	return Out;
}

bool UFrontEndComponent::HasSaveToReplace(FName GarageId) const
{
	const UGarageCatalog* Catalog = GetGarageCatalog();
	const FGarageSite* Site = Catalog ? Catalog->Find(GarageId) : nullptr;
	return Site && USaveGameSubsystem::HasSaveForMap(UMapTravelSubsystem::GetMapPath(Site->MapIndex));
}

bool UFrontEndComponent::CanContinue() const
{
	if (bHasDriven)
	{
		return true;   // ESC jugando: siempre se puede volver
	}
	const UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	const USaveGameSubsystem* Saves = GI ? GI->GetSubsystem<USaveGameSubsystem>() : nullptr;
	return Saves && Saves->HasGame();
}

void UFrontEndComponent::OpenNewGame()
{
	if (State == EFrontEndState::Menu && !bFadingOut && GetNewGameSpec())
	{
		GoTo(EFrontEndState::NewGame, 0.5f);
	}
}

void UFrontEndComponent::CancelNewGame()
{
	if (State == EFrontEndState::NewGame && !bFadingOut)
	{
		GoTo(EFrontEndState::Menu, 0.5f);
	}
}

bool UFrontEndComponent::ConfirmNewGame(const FString& CompanyName, FName GarageId)
{
	const UNewGameSpec* Spec = GetNewGameSpec();
	const UGarageCatalog* Catalog = GetGarageCatalog();
	const FGarageSite* Site = Catalog ? Catalog->Find(GarageId) : nullptr;
	const FString Name = CompanyName.TrimStartAndEnd();
	if (State != EFrontEndState::NewGame || bFadingOut || !Spec || Name.IsEmpty() || !Site || !Catalog->Layout
		|| UMapTravelSubsystem::GetMapPath(Site->MapIndex).IsEmpty())
	{
		return false;
	}
	// Se anota y recién se aplica al terminar la cinemática (la partida actual sigue intacta hasta ese momento).
	NewCompanyName = Name.Left(Spec->CompanyNameMaxChars);
	NewGarageId = GarageId;
	GoTo(EFrontEndState::Intro, 1.2f);
	return true;
}

void UFrontEndComponent::SkipIntro()
{
	// Medio segundo de gracia: que no se saltee con la misma tecla que confirmó.
	if (State == EFrontEndState::Intro && !bFadingOut && StateTime > 0.5f)
	{
		FinishIntro();
	}
}

void UFrontEndComponent::UpdateIntro()
{
	const UNewGameSpec* Spec = GetNewGameSpec();
	const float Seconds = Spec ? Spec->IntroSeconds : 10.f;
	Progress = FMath::Clamp(StateTime / FMath::Max(Seconds, 0.1f), 0.f, 1.f);
	if (!bFadingOut && StateTime >= Seconds)
	{
		FinishIntro();
	}
}

void UFrontEndComponent::FinishIntro()
{
	const UNewGameSpec* Spec = GetNewGameSpec();
	UGameInstance* GI = GetWorld()->GetGameInstance();
	USaveGameSubsystem* Saves = GI ? GI->GetSubsystem<USaveGameSubsystem>() : nullptr;
	UMapTravelSubsystem* Travel = GI ? GI->GetSubsystem<UMapTravelSubsystem>() : nullptr;
	const UGarageCatalog* Catalog = GetGarageCatalog();
	const FGarageSite* Site = Catalog ? Catalog->Find(NewGarageId) : nullptr;
	if (bIntroFinished || !Spec || !Saves || !Travel || !Site || !Catalog->Layout)
	{
		return;
	}
	bIntroFinished = true;
	// La partida nueva: la anterior pasa a Respaldos y se abre el mapa de la ciudad (con la pantalla de carga). Al
	// llegar, el guardado pone la plata, el galpón, el camión de 650.000 km y la empresa, y ubica en el galpón el camión
	// (playón), el acoplado (adentro) y el chofer (los lugares de DA_GarageLayout llevados al mundo).
	FNewGameRequest Request;
	Request.CompanyName = NewCompanyName;
	Request.HomeGarageId = Site->Id;
	Request.StartMoney = Spec->StartMoney;
	Request.OdometerKm = Spec->TruckOdometerKm;
	Request.TruckTransform = Catalog->Layout->TruckSpot * Site->Transform;
	Request.TrailerTransform = Catalog->Layout->TrailerSpot * Site->Transform;
	Request.PlayerTransform = Catalog->Layout->PlayerSpot * Site->Transform;
	Saves->StartNewGame(Request, UMapTravelSubsystem::GetMapPath(Site->MapIndex));
	bHasDriven = false;
	Travel->TravelTo(GetWorld(), Site->MapIndex);
}

void UFrontEndComponent::QuitGame()
{
	if (bFadingOut)
	{
		return;
	}
	// Guardar antes de salir (en el lugar donde quedó el jugador).
	if (UGameInstance* GI = GetWorld()->GetGameInstance())
	{
		if (USaveGameSubsystem* Saves = GI->GetSubsystem<USaveGameSubsystem>())
		{
			Saves->SaveGame(GetWorld(), Cast<AArgenTruckPlayerController>(GetOwner()));
		}
	}
	bQuitAfterFade = true;
	bFadingOut = true;
	FadeSpeed = 1.6f;
}

void UFrontEndComponent::SetMenuMode(bool bMenu)
{
	APlayerController* PC = Cast<APlayerController>(GetOwner());
	UWorld* World = GetWorld();
	if (!PC || !World)
	{
		return;
	}
	UGameplayStatics::SetGamePaused(World, bMenu);
	if (bMenu)
	{
		if (!CameraRig)
		{
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			CameraRig = World->SpawnActor<AMenuCameraRig>(AMenuCameraRig::StaticClass(), FTransform::Identity, Params);
		}
		if (CameraRig)
		{
			CameraRig->Setup(FindShowcaseActor(), Style ? Style->OrbitDistanceM : 14.f, Style ? Style->OrbitHeightM : 3.2f, Style ? Style->OrbitSeconds : 90.f);
			PC->SetViewTargetWithBlend(CameraRig, 0.f);
		}
	}
	else if (PC->GetPawn() && PC->GetViewTarget() == CameraRig)
	{
		PC->SetViewTargetWithBlend(PC->GetPawn(), 0.f);
	}
}

AActor* UFrontEndComponent::FindShowcaseActor() const
{
	const APlayerController* PC = Cast<APlayerController>(GetOwner());
	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	if (ATruckVehicle* Driving = Cast<ATruckVehicle>(Pawn))
	{
		return Driving;
	}
	// A pie: el camión más cercano al chofer (el suyo, normalmente al lado).
	ATruckVehicle* Best = nullptr;
	double BestDist = TNumericLimits<double>::Max();
	for (TActorIterator<ATruckVehicle> It(GetWorld()); It; ++It)
	{
		const double D = Pawn ? FVector::DistSquared(It->GetActorLocation(), Pawn->GetActorLocation()) : 0.0;
		if (D < BestDist)
		{
			BestDist = D;
			Best = *It;
		}
	}
	return Best ? static_cast<AActor*>(Best) : static_cast<AActor*>(Pawn);
}

bool UFrontEndComponent::IsWorldStreamed() const
{
	const UWorldPartitionSubsystem* WP = GetWorld()->GetSubsystem<UWorldPartitionSubsystem>();
	return !WP || WP->IsStreamingCompleted();
}

void UFrontEndComponent::UpdateSplash(float DeltaTime)
{
	if (bFadingOut)
	{
		return;
	}
	// Lo que de verdad hace falta antes del menú (y se aprovecha la pantalla para cargarlo):
	// 1. la partida (camión y chofer en su lugar), 2. el mapa alrededor (World Partition),
	// 3. los sombreadores (los primeros cuadros no dan tirones), 4. las imágenes de la carga, 5. tiempo para leer.
	UWorld* World = GetWorld();
	const bool bSaveReady = USaveGameSubsystem::IsPlayerReady(World) && StateTime > 1.f;
	const bool bWorld = bSaveReady && IsWorldStreamed();
	int32 Shaders = static_cast<int32>(FShaderPipelineCache::NumPrecompilesRemaining());
#if WITH_EDITOR
	if (GShaderCompilingManager)
	{
		Shaders += GShaderCompilingManager->GetNumRemainingJobs();
	}
#endif
	static int32 MaxShaders = 1;
	MaxShaders = FMath::Max(MaxShaders, Shaders);
	const float ShaderFraction = 1.f - static_cast<float>(Shaders) / MaxShaders;
	const float ImagesFraction = ImagesHandle.IsValid() ? ImagesHandle->GetProgress() : 1.f;
	const float MinSeconds = Style ? Style->MinSplashSeconds : 3.f;
	const float TimeFraction = FMath::Clamp(StateTime / FMath::Max(MinSeconds, 0.1f), 0.f, 1.f);

	const float NewProgress = 0.2f * (bSaveReady ? 1.f : 0.f) + 0.35f * (bWorld ? 1.f : 0.f) + 0.2f * ShaderFraction
		+ 0.1f * ImagesFraction + 0.15f * TimeFraction;
	Progress = FMath::Max(Progress, NewProgress);
	if (!bSaveReady)
	{
		StatusText = LOCTEXT("SplashSave", "Cargando tu partida...");
	}
	else if (!bWorld)
	{
		StatusText = LOCTEXT("SplashWorld", "Cargando el mapa alrededor de tu camión...");
	}
	else if (Shaders > 0)
	{
		StatusText = FText::Format(LOCTEXT("SplashShaders", "Preparando los gráficos ({0} sombreadores)..."), FText::AsNumber(Shaders));
	}
	else if (ImagesFraction < 1.f)
	{
		StatusText = LOCTEXT("SplashImages", "Cargando imágenes...");
	}
	else
	{
		StatusText = LOCTEXT("SplashReady", "Listo");
	}
	const bool bDone = bSaveReady && bWorld && Shaders == 0 && ImagesFraction >= 1.f && TimeFraction >= 1.f;
	if (bDone || StateTime > MaxScreenSeconds)
	{
		Progress = 1.f;
		GoTo(EFrontEndState::Menu, 1.f);
	}
}

void UFrontEndComponent::UpdateLoading(float DeltaTime)
{
	// Imágenes y datos curiosos.
	const float ImageSeconds = Style ? Style->ImageSeconds : 6.f;
	ImageTime += DeltaTime;
	if (ImageTime >= ImageSeconds)
	{
		ImageTime = 0.f;
		++ImageIndex;
	}
	TipTime += DeltaTime;
	if (TipTime >= (Style ? Style->TipSeconds : 9.f))
	{
		NextTip();
	}
	if (bFadingOut)
	{
		return;
	}
	if (bTraveling)
	{
		// Viaje a otro mapa: con la pantalla de carga ya a la vista, se abre el otro mapa (el juego se queda quieto
		// mientras lo lee; la pantalla sigue ahí). Ejemplo: ArgenTruck.Mapa 2 -> 0,6 s de carga y se abre la prueba.
		Progress = FMath::Min(StateTime / 0.6f, 1.f) * 0.15f;
		StatusText = LOCTEXT("LoadTravel", "Viajando...");
		if (StateTime > 0.6f)
		{
			bTraveling = false;
			if (UMapTravelSubsystem* Travel = GetWorld()->GetGameInstance()->GetSubsystem<UMapTravelSubsystem>())
			{
				Travel->OpenNow(GetWorld());
			}
		}
		return;
	}
	// Lo que se prepara antes de manejar: el mapa alrededor, el tránsito (ya en las rutas: se llena acá, con
	// la pantalla tapando) y el campo (las plantas cercanas). Ejemplo: "Llenando las rutas de tránsito...".
	UWorld* World = GetWorld();
	const bool bWorld = IsWorldStreamed();
	float TrafficFill = 1.f;
	if (UTrafficSubsystem* Traffic = UTrafficSubsystem::Get(World))
	{
		Traffic->PrewarmPopulation();
		TrafficFill = Traffic->GetPopulationFill();
	}
	int32 Pending = 0;
	for (TActorIterator<AFieldDressing> It(World); It; ++It)
	{
		Pending += It->GetPendingTiles();
	}
	static int32 MaxPending = 1;
	MaxPending = StateTime < 0.2f ? FMath::Max(1, Pending) : FMath::Max(MaxPending, Pending);
	const float FieldFraction = 1.f - static_cast<float>(Pending) / MaxPending;
	const float MinSeconds = Style ? Style->MinLoadingSeconds : 5.f;
	const float TimeFraction = FMath::Clamp(StateTime / FMath::Max(MinSeconds, 0.1f), 0.f, 1.f);
	// Partida nueva: el camión, el acoplado y el chofer todavía se están ubicando en el galpón.
	const USaveGameSubsystem* Saves = World->GetGameInstance() ? World->GetGameInstance()->GetSubsystem<USaveGameSubsystem>() : nullptr;
	const bool bPlacing = Saves && Saves->IsPlacingNewGame();
	const float NewProgress = 0.3f * (bWorld ? 1.f : 0.f) + 0.25f * TrafficFill + 0.25f * FieldFraction + 0.2f * TimeFraction;
	Progress = FMath::Max(Progress, NewProgress);
	StatusText = bPlacing ? LOCTEXT("LoadGarage", "Abriendo tu galpón...")
		: !bWorld ? LOCTEXT("LoadWorld", "Cargando el mapa...")
		: TrafficFill < 0.95f ? LOCTEXT("LoadTraffic", "Llenando las rutas de tránsito...")
		: Pending > 0 ? LOCTEXT("LoadField", "Sembrando el campo...")
		: LOCTEXT("LoadTrip", "Preparando el viaje...");
	const bool bDone = bWorld && !bPlacing && TrafficFill >= 0.95f && Pending == 0 && TimeFraction >= 1.f;
	if (bDone || StateTime > MaxScreenSeconds)
	{
		Progress = 1.f;
		GoTo(EFrontEndState::Playing, 1.f);
	}
}

UTexture2D* UFrontEndComponent::GetLoadingImage(int32 Offset) const
{
	if (!Style || Style->LoadingImages.IsEmpty())
	{
		return nullptr;
	}
	const int32 N = Style->LoadingImages.Num();
	return Style->LoadingImages[((ImageIndex + Offset) % N + N) % N].Get();
}

float UFrontEndComponent::GetImageBlend() const
{
	// La imagen nueva aparece en 1,2 s sobre la anterior.
	return FMath::Clamp(ImageTime / 1.2f, 0.f, 1.f);
}

float UFrontEndComponent::GetImageZoom() const
{
	// Se acerca un 8 % mientras se ve. Ejemplo: a la mitad, x1,04.
	const float ImageSeconds = Style ? Style->ImageSeconds : 6.f;
	return 1.f + 0.08f * FMath::Clamp(ImageTime / ImageSeconds, 0.f, 1.f);
}

const FLoadingTipRow* UFrontEndComponent::GetTip() const
{
	if (!Style || !Style->Tips || TipRows.IsEmpty())
	{
		return nullptr;
	}
	return Style->Tips->FindRow<FLoadingTipRow>(TipRows[TipIndex % TipRows.Num()], TEXT("Menú"));
}

void UFrontEndComponent::NextTip()
{
	++TipIndex;
	TipTime = 0.f;
}

FText UFrontEndComponent::GetMoneyText() const
{
	const UWalletSubsystem* Wallet = GetWorld() && GetWorld()->GetGameInstance() ? GetWorld()->GetGameInstance()->GetSubsystem<UWalletSubsystem>() : nullptr;
	return Wallet ? UWalletSubsystem::FormatPesos(Wallet->GetMoney()) : FText::GetEmpty();
}

FText UFrontEndComponent::GetDateText() const
{
	const ADayNightCycle* Clock = ADayNightCycle::Get(this);
	return Clock ? FText::Format(LOCTEXT("MenuDate", "{0}  ·  {1}"), Clock->GetDateText(), Clock->GetClockText()) : FText::GetEmpty();
}

FText UFrontEndComponent::GetCompanyText() const
{
	const UGameInstance* GI = GetWorld() ? GetWorld()->GetGameInstance() : nullptr;
	const USaveGameSubsystem* Saves = GI ? GI->GetSubsystem<USaveGameSubsystem>() : nullptr;
	return Saves ? FText::FromString(Saves->GetCompanyName()) : FText::GetEmpty();
}

FText UFrontEndComponent::GetPlaceText() const
{
	// Dónde está el camión. Ejemplo: "Tu camión: RN 188, km 160". Lejos de una ruta con mojones: nada.
	const AActor* Truck = FindShowcaseActor();
	int32 Km = 0;
	float Meters = 0.f;
	FString Route;
	if (const AGeoReference* Geo = AGeoReference::Get(this); Geo && Truck && Geo->FindNearestRouteKm(Truck->GetActorLocation(), Route, Km, Meters) && Meters < 5000.f)
	{
		return FText::Format(LOCTEXT("MenuPlace", "Tu camión: {0}, km {1}"), FText::FromString(Route), FText::AsNumber(Km));
	}
	return CanContinue() ? LOCTEXT("MenuPlaceNone", "Seguir donde quedaste") : LOCTEXT("MenuNoSave", "No hay partida guardada");
}

#undef LOCTEXT_NAMESPACE
